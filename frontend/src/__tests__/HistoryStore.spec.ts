import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

import { setLocalToken } from '../api/profiles'
import { useChatStore } from '../stores/chat'
import { useHistoryStore } from '../stores/history'

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

const profile = {
  name: '主配置',
  base_url: 'https://api.example.com',
  model: 'claude-sonnet-4-5',
  effort: 'high' as const,
}

const summary = {
  id: 'h1',
  title: 'Fix login',
  created_at: '2026-11-28T10:00:00Z',
  updated_at: '2026-11-28T10:05:00Z',
  tool_id: 'claude_code',
  profile_id: 'p1',
  profile,
  cwd: '/home/dev/project',
  status: 'closed' as const,
  archived: false,
  cli_version: '2.1.332',
  total_cost_usd: 0.02,
  message_count: 2,
  resumable: true,
}

const detail = {
  ...summary,
  cli_session_id: 'cli-1',
  messages: [
    {
      kind: 'user' as const,
      text: 'hello',
      tool_name: null,
      tool_input: null,
      tool_result: null,
      tool_is_error: false,
      tool_use_id: null,
    },
    {
      kind: 'assistant' as const,
      text: 'hi',
      tool_name: null,
      tool_input: null,
      tool_result: null,
      tool_is_error: false,
      tool_use_id: null,
    },
  ],
  turn_count: 1,
}

const resumedSession = {
  session_id: 's2',
  profile_id: 'p1',
  cwd: '/home/dev/project',
  state: 'open',
  cli_session_id: 'cli-1',
  total_cost_usd: 0.02,
  model: 'claude-sonnet-4-5',
  effort: 'high',
  history_id: 'h1',
  resumed: true,
  profile_name: '主配置',
  profile_snapshot: profile,
}

function listResponse(items: unknown[]): Response {
  return jsonResponse({ items, total: items.length, limit: 50, offset: 0 })
}

describe('history store', () => {
  beforeEach(() => {
    setLocalToken('test-token')
    setActivePinia(createPinia())
    window.sessionStorage.clear()
  })

  afterEach(() => {
    setLocalToken(null)
    vi.unstubAllGlobals()
  })

  it('loads the list, selects a conversation and archives it', async () => {
    const calls: Array<{ url: string; method: string }> = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        const method = init?.method ?? 'GET'
        calls.push({ url, method })
        if (url.startsWith('/api/history?')) {
          return listResponse([summary])
        }
        if (url === '/api/history/h1' && method === 'GET') {
          return jsonResponse(detail)
        }
        if (url === '/api/history/h1/archive') {
          return jsonResponse({ id: 'h1', archived: true })
        }
        return jsonResponse({ code: 'history_not_found', message: 'missing' }, 404)
      }),
    )

    const store = useHistoryStore()
    await store.load()
    expect(store.items).toHaveLength(1)
    expect(store.items[0]?.title).toBe('Fix login')

    expect(await store.select('h1')).toBe(true)
    expect(store.selected?.messages).toHaveLength(2)

    await store.archive('h1')
    expect(calls.some((call) => call.url === '/api/history/h1/archive' && call.method === 'POST')).toBe(
      true,
    )
    expect(store.selected?.archived).toBe(true)
  })

  it('switches to archived history', async () => {
    const urls: string[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        urls.push(String(input))
        return listResponse([])
      }),
    )

    const store = useHistoryStore()
    await store.setArchived(true)
    expect(store.archived).toBe(true)
    expect(urls.some((url) => url.includes('archived=true'))).toBe(true)
  })

  it('resumes a conversation into the chat store', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        if (url.startsWith('/api/history?')) {
          return listResponse([summary])
        }
        if (url === '/api/history/h1') {
          return jsonResponse(detail)
        }
        if (url === '/api/chat/sessions' && init?.method === 'POST') {
          return jsonResponse(resumedSession, 201)
        }
        return jsonResponse({}, 404)
      }),
    )

    const history = useHistoryStore()
    const chat = useChatStore()
    await history.load()
    await history.select('h1')

    expect(await history.resume()).toBe(true)
    expect(history.resumeError).toBeNull()
    expect(chat.transcript.sessionId).toBe('s2')
    expect(chat.historyId).toBe('h1')
    expect(chat.resumedFrom?.createdAt).toBe('2026-11-28T10:00:00Z')
    expect(chat.resumedFrom?.profileName).toBe('主配置')
    expect(chat.transcript.items.map((item) => item.kind)).toEqual(['message', 'message'])
    expect(chat.transcript.items[0]).toMatchObject({ role: 'user', text: 'hello' })
  })

  it('keeps the page on resume failure and exposes the raw error', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        if (url.startsWith('/api/history?')) {
          return listResponse([summary])
        }
        if (url === '/api/history/h1') {
          return jsonResponse(detail)
        }
        if (url === '/api/chat/sessions' && init?.method === 'POST') {
          return jsonResponse({ code: 'history_readonly', message: '会话文件缺失' }, 409)
        }
        return jsonResponse({}, 404)
      }),
    )

    const history = useHistoryStore()
    const chat = useChatStore()
    await history.load()
    await history.select('h1')

    expect(await history.resume()).toBe(false)
    expect(history.resumeError).toBe('会话文件缺失')
    expect(history.resumeErrorCode).toBe('history_readonly')
    expect(chat.transcript.items).toHaveLength(0)
    expect(chat.transcript.sessionId).toBeNull()
  })
})
