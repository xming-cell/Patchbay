import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

import { setLocalToken } from '../api/profiles'
import { useChatStore } from '../stores/chat'

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

function sseResponse(chunks: string[]): Response {
  const encoder = new TextEncoder()
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) {
        controller.enqueue(encoder.encode(chunk))
      }
      controller.close()
    },
  })
  return { ok: true, status: 200, body } as unknown as Response
}

function frame(payload: unknown): string {
  return 'data: ' + JSON.stringify(payload) + '\n\n'
}

const session = {
  session_id: 's1',
  profile_id: 'p1',
  cwd: '/home/dev/project',
  state: 'open',
  cli_session_id: null,
  total_cost_usd: 0,
  model: 'claude-sonnet-4-5',
  effort: 'high',
  history_id: null,
  resumed: false,
  profile_name: null,
  profile_snapshot: null,
}

const selection = {
  profileId: 'p1',
  cwd: '/home/dev/project',
  model: 'claude-sonnet-4-5',
  effort: 'high' as const,
}

describe('chat store', () => {
  beforeEach(() => {
    setLocalToken('test-token')
    setActivePinia(createPinia())
    window.sessionStorage.clear()
  })

  afterEach(() => {
    setLocalToken(null)
    vi.unstubAllGlobals()
  })

  it('opens a session, streams text and applies usage', async () => {
    const calls: Array<{ url: string; body: string | null }> = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        calls.push({ url, body: typeof init?.body === 'string' ? init.body : null })
        if (url === '/api/chat/sessions') {
          return jsonResponse(session)
        }
        return sseResponse([
          frame({ type: 'session_started', seq: 0, session_id: 'cli-1', model: 'm', cwd: '/tmp', tools: [], permission_mode: null }),
          frame({ type: 'assistant_delta', seq: 1, text: '你' }),
          frame({ type: 'assistant_delta', seq: 2, text: '好' }),
          frame({ type: 'result', seq: 3, subtype: 'success', is_error: false, num_turns: 1, duration_ms: 1, total_cost_usd: 0.01, usage: { input_tokens: 3, output_tokens: 4 }, result_text: null, session_id: 's1' }),
          frame({ type: 'turn_end', seq: 4, reason: 'completed' }),
        ])
      }),
    )

    const store = useChatStore()
    const sent = await store.send('hello', selection)

    expect(sent).toBe(true)
    expect(calls[0]?.url).toBe('/api/chat/sessions')
    expect(JSON.parse(calls[0]?.body ?? '{}')).toMatchObject({
      profile_id: 'p1',
      cwd: '/home/dev/project',
      model: 'claude-sonnet-4-5',
      effort: 'high',
    })
    expect(store.transcript.items).toHaveLength(2)
    expect(store.transcript.items[0]).toMatchObject({ kind: 'message', role: 'user', text: 'hello' })
    expect(store.transcript.items[1]).toMatchObject({
      kind: 'message',
      role: 'assistant',
      text: '你好',
    })
    expect(store.transcript.lastTurn).toBe('completed')
    expect(store.transcript.usage).toEqual({
      totalCostUsd: 0.01,
      inputTokens: 3,
      outputTokens: 4,
    })
    expect(store.locked).toBe(true)
    expect(store.phase).toBe('idle')
    expect(store.transcript.sessionId).toBe('s1')
  })

  it('renders tool cards and keeps the assistant bubble above them', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        if (String(input) === '/api/chat/sessions') {
          return jsonResponse(session)
        }
        return sseResponse([
          frame({ type: 'assistant_delta', seq: 1, text: '我先看一下。' }),
          frame({ type: 'tool_use', seq: 2, tool_use_id: 't1', name: 'Read', input: { file_path: '/a.ts' } }),
          frame({ type: 'tool_result', seq: 3, tool_use_id: 't1', content: [{ type: 'text', text: 'file body' }], is_error: false }),
          frame({ type: 'turn_end', seq: 4, reason: 'completed' }),
        ])
      }),
    )

    const store = useChatStore()
    await store.send('look', selection)

    expect(store.transcript.items).toHaveLength(3)
    expect(store.transcript.items[1]).toMatchObject({
      kind: 'message',
      role: 'assistant',
      text: '我先看一下。',
    })
    expect(store.transcript.items[2]).toMatchObject({
      kind: 'tool',
      call: { name: 'Read', input: { file_path: '/a.ts' }, result: 'file body', running: false },
    })
  })

  it('records thinking and splits text blocks around tool calls', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        if (String(input) === '/api/chat/sessions') {
          return jsonResponse(session)
        }
        return sseResponse([
          frame({ type: 'thinking_delta', seq: 1, text: '先想' }),
          frame({ type: 'assistant_delta', seq: 2, text: '我看一下。' }),
          frame({ type: 'tool_use', seq: 3, tool_use_id: 't1', name: 'Read', input: { file_path: '/a.ts' } }),
          frame({ type: 'tool_result', seq: 4, tool_use_id: 't1', content: 'ok', is_error: false }),
          frame({ type: 'assistant_delta', seq: 5, text: '结论。' }),
          frame({ type: 'turn_end', seq: 6, reason: 'completed' }),
        ])
      }),
    )

    const store = useChatStore()
    await store.send('look', selection)

    expect(store.transcript.items.map((item) => item.kind)).toEqual([
      'message',
      'thinking',
      'message',
      'tool',
      'message',
    ])
    expect(store.transcript.items[1]).toMatchObject({ kind: 'thinking', text: '先想' })
    expect(store.transcript.items[2]).toMatchObject({
      kind: 'message',
      role: 'assistant',
      text: '我看一下。',
    })
    expect(store.transcript.items[4]).toMatchObject({
      kind: 'message',
      role: 'assistant',
      text: '结论。',
    })
  })

  it('retries a failed turn without adding another user bubble', async () => {
    let turn = 0
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        if (String(input) === '/api/chat/sessions') {
          return jsonResponse(session)
        }
        turn += 1
        if (turn === 1) {
          return jsonResponse({ code: 'chat_busy', message: 'busy' }, 409)
        }
        return sseResponse([
          frame({ type: 'assistant_delta', seq: 1, text: '好了' }),
          frame({ type: 'turn_end', seq: 2, reason: 'completed' }),
        ])
      }),
    )

    const store = useChatStore()
    await store.send('hello', selection)
    expect(store.canRetry).toBe(true)
    expect(store.transcript.items).toHaveLength(1)

    await store.retry()
    expect(store.transcript.items).toHaveLength(2)
    expect(store.transcript.items[0]).toMatchObject({ role: 'user', text: 'hello' })
    expect(store.transcript.items[1]).toMatchObject({ role: 'assistant', text: '好了' })
    expect(store.canRetry).toBe(false)
  })

  it('does not add a user bubble when opening the session is unauthorized', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => jsonResponse({ code: 'unauthorized', message: 'token' }, 401)),
    )

    const store = useChatStore()
    const sent = await store.send('hello', selection)

    expect(sent).toBe(false)
    expect(store.transcript.items).toHaveLength(0)
    expect(store.unauthorized).toBe(true)
    expect(store.error).toContain('本地访问令牌')
  })

  it('sends a second turn on the same session', async () => {
    let turns = 0
    const turnUrls: string[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url === '/api/chat/sessions') {
          return jsonResponse(session)
        }
        turns += 1
        turnUrls.push(url)
        return sseResponse([
          frame({ type: 'session_started', seq: 0, session_id: 'cli-' + String(turns), model: 'm', cwd: '/tmp', tools: [], permission_mode: null }),
          frame({ type: 'assistant_delta', seq: 1, text: turns === 1 ? '一' : '二' }),
          frame({ type: 'turn_end', seq: 2, reason: 'completed' }),
        ])
      }),
    )

    const store = useChatStore()
    await store.send('first', selection)
    await store.send('second', selection)

    expect(turns).toBe(2)
    expect(turnUrls).toEqual([
      '/api/chat/sessions/s1/turns',
      '/api/chat/sessions/s1/turns',
    ])
    expect(store.transcript.items).toHaveLength(4)
    expect(store.transcript.items[2]).toMatchObject({ role: 'user', text: 'second' })
    expect(store.transcript.items[3]).toMatchObject({ role: 'assistant', text: '二' })
  })

  it('stops once and keeps reading until the interrupted turn ends', async () => {
    let streamController: ReadableStreamDefaultController<Uint8Array> | null = null
    let interrupts = 0
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url === '/api/chat/sessions') {
          return jsonResponse(session)
        }
        if (url.endsWith('/interrupt')) {
          interrupts += 1
          return jsonResponse({ ok: true })
        }
        const body = new ReadableStream<Uint8Array>({
          start(controller) {
            streamController = controller
            controller.enqueue(new TextEncoder().encode(frame({ type: 'assistant_delta', seq: 1, text: '半截' })))
          },
        })
        return { ok: true, status: 200, body } as unknown as Response
      }),
    )

    const store = useChatStore()
    const sending = store.send('hello', selection)
    await vi.waitFor(() => expect(streamController).not.toBeNull())
    await vi.waitFor(() => expect(store.phase).toBe('streaming'))

    await store.stop()
    await store.stop()
    expect(interrupts).toBe(1)
    expect(store.phase).toBe('stopping')

    streamController!.enqueue(new TextEncoder().encode(frame({ type: 'turn_end', seq: 2, reason: 'interrupted' })))
    streamController!.close()
    await sending

    expect(store.phase).toBe('idle')
    expect(store.transcript.items[1]).toMatchObject({ role: 'assistant', text: '半截' })
    expect(store.transcript.lastTurn).toBe('interrupted')
    expect(store.canRetry).toBe(false)
  })

  it('stops showing a tool call as running when its stream ends unexpectedly', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        if (String(input) === '/api/chat/sessions') {
          return jsonResponse(session)
        }
        return sseResponse([
          frame({
            type: 'tool_use',
            seq: 1,
            tool_use_id: 't1',
            name: 'Read',
            input: { file_path: '/a.ts' },
          }),
        ])
      }),
    )

    const store = useChatStore()
    await store.send('look', selection)

    const tool = store.transcript.items.find((item) => item.kind === 'tool')
    expect(tool).toMatchObject({ call: { running: false } })
    expect(store.transcript.lastTurn).toBe('failed')
    expect(store.canRetry).toBe(false)
  })

  it('records the active chat and restores it after a refresh', async () => {
    const active = {
      ...session,
      history_id: 'h1',
      resumed: false,
      profile_name: '主配置',
      profile_snapshot: null,
    }
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        if (url === '/api/chat/sessions' && init?.method === 'POST') {
          return jsonResponse(active)
        }
        if (url === '/api/chat/sessions/s1' && (init?.method ?? 'GET') === 'GET') {
          return jsonResponse(active)
        }
        if (url === '/api/history/h1') {
          return jsonResponse({
  id: 'h1',
  title: 'Fix login',
  created_at: '2026-11-28T10:00:00Z',
  updated_at: '2026-11-28T10:05:00Z',
  tool_id: 'claude_code',
  profile_id: 'p1',
  profile: {
    name: '主配置',
    base_url: 'https://api.example.com',
    model: 'claude-sonnet-4-5',
    effort: 'high',
  },
  cwd: '/home/dev/project',
  status: 'closed',
  archived: false,
  cli_version: '2.1.332',
  total_cost_usd: 0.02,
  message_count: 2,
  resumable: true,
  cli_session_id: 'cli-1',
  messages: [
    { kind: 'user', text: 'hello', tool_name: null, tool_input: null, tool_result: null, tool_is_error: false, tool_use_id: null },
    { kind: 'assistant', text: 'hi', tool_name: null, tool_input: null, tool_result: null, tool_is_error: false, tool_use_id: null },
  ],
  turn_count: 1,
})
        }
        return sseResponse([
          frame({ type: 'assistant_delta', seq: 1, text: 'first' }),
          frame({ type: 'turn_end', seq: 2, reason: 'completed' }),
        ])
      }),
    )

    const store = useChatStore()
    await store.send('hello', selection)
    const raw = window.sessionStorage.getItem('patchbay.active-chat')
    expect(raw).not.toBeNull()
    expect(JSON.parse(raw ?? '{}')).toEqual({ sessionId: 's1', historyId: 'h1' })

    setActivePinia(createPinia())
    const restored = useChatStore()
    expect(await restored.restoreActive()).toBe(true)
    expect(restored.transcript.sessionId).toBe('s1')
    expect(restored.historyId).toBe('h1')
    expect(restored.resumedFrom).toBeNull()
    expect(restored.transcript.items[0]).toMatchObject({ role: 'user', text: 'hello' })
    expect(restored.transcript.usage.totalCostUsd).toBe(0.02)
  })

  it('forgets the active chat when the backend lost the session', async () => {
    window.sessionStorage.setItem(
      'patchbay.active-chat',
      JSON.stringify({ sessionId: 's1', historyId: 'h1' }),
    )
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => jsonResponse({ code: 'chat_session_not_found', message: 'missing' }, 404)),
    )

    const store = useChatStore()
    expect(await store.restoreActive()).toBe(false)
    expect(window.sessionStorage.getItem('patchbay.active-chat')).toBeNull()
    expect(store.transcript.sessionId).toBeNull()
  })

  it('clears the active chat when starting a new conversation', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        if (url === '/api/chat/sessions' && init?.method === 'POST') {
          return jsonResponse({ ...session, history_id: 'h1' })
        }
        if (url === '/api/chat/sessions/s1' && init?.method === 'DELETE') {
          return jsonResponse({ ok: true })
        }
        return sseResponse([
          frame({ type: 'assistant_delta', seq: 1, text: 'ok' }),
          frame({ type: 'turn_end', seq: 2, reason: 'completed' }),
        ])
      }),
    )

    const store = useChatStore()
    await store.send('hello', selection)
    expect(window.sessionStorage.getItem('patchbay.active-chat')).not.toBeNull()

    await store.newConversation()
    expect(window.sessionStorage.getItem('patchbay.active-chat')).toBeNull()
    expect(store.historyId).toBeNull()
    expect(store.transcript.sessionId).toBeNull()
  })
})