import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { nextTick } from 'vue'
import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'

import AiView from '../views/AiView.vue'
import { setLocalToken, type Profile } from '../api/profiles'
import { useWorkspacesStore } from '../stores/workspaces'

function makeResponse(body: unknown): Response {
  return {
    ok: true,
    status: 200,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

function makeErrorResponse(body: unknown, status: number): Response {
  return {
    ok: false,
    status,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

function makeProfile(): Profile {
  return {
    id: 'p1',
    tool_id: 'claude_code',
    name: '主配置',
    base_url: 'https://api.example.com/v1',
    auth_kind: 'auth_token',
    model_map: {
      main: 'claude-sonnet-4-5',
      opus: null,
      sonnet: null,
      haiku: null,
      fable: null,
      small_fast: null,
      subagent: null,
    },
    effort: 'high',
    model_settings: {},
    extra_env: {},
    source: 'manual',
    source_id: null,
    is_default: true,
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
    has_secret: true,
  }
}

const listing = {
  path: '/home/dev',
  parent: '/home',
  entries: [{ name: 'project', path: '/home/dev/project' }],
  shortcuts: [{ name: '主目录', path: '/home/dev' }],
}

function installFetch(configured: boolean): string[] {
  const calls: string[] = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      calls.push(url)
      if (url.startsWith('/api/workspaces')) {
        return makeResponse(listing)
      }
      return makeResponse(configured ? [makeProfile()] : [])
    }),
  )
  return calls
}

function mountView() {
  const pinia = createPinia()
  setActivePinia(pinia)
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/ai', component: AiView },
      { path: '/history', component: { template: '<div>history</div>' } },
      { path: '/:pathMatch(.*)*', redirect: '/ai' },
    ],
  })
  void router.push('/ai')
  return mount(AiView, { global: { plugins: [pinia, router] } })
}

describe('AiView', () => {
  beforeEach(() => {
    setLocalToken('test-token')
    window.sessionStorage.clear()
  })

  afterEach(() => {
    setLocalToken(null)
    vi.unstubAllGlobals()
  })

  it('shows the first-run wizard and disables the composer when unconfigured', async () => {
    installFetch(false)
    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.find('[data-testid="onboarding-wizard"]').exists()).toBe(true)
    expect(wrapper.find('.chat-empty').exists()).toBe(false)
    expect(wrapper.text()).toContain('先配好一份 AI 配置')
    expect(wrapper.find('textarea').attributes('disabled')).toBeDefined()
    expect(wrapper.find('textarea').attributes('placeholder')).toContain('先添加默认配置')
    expect(wrapper.find('[aria-label="发送"]').attributes('disabled')).toBeDefined()
  })

  it('keeps the topbar inside the chat column', async () => {
    installFetch(false)
    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.find('.ai > .topbar').exists()).toBe(false)
    expect(wrapper.find('.chat > .topbar').exists()).toBe(true)
    expect(wrapper.find('.ai-body > .tool-rail-desktop').exists()).toBe(true)
  })

  it('hides the wizard for this session when skipped, without persisting a flag', async () => {
    installFetch(false)
    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('[data-testid="wizard-skip"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="onboarding-wizard"]').exists()).toBe(false)
    expect(window.localStorage.length).toBe(0)
    const sessionKeys = Array.from(
      { length: window.sessionStorage.length },
      (_, index) => window.sessionStorage.key(index),
    )
    expect(sessionKeys.filter((key) => /onboard|wizard|first-run/i.test(key ?? ''))).toEqual([])

    const again = mountView()
    await flushPromises()
    expect(again.find('[data-testid="onboarding-wizard"]').exists()).toBe(true)
  })

  it('shows the default profile model and effort when configured', async () => {
    installFetch(true)
    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.text()).toContain('选择一个工作区开始')
    expect(wrapper.text()).toContain('claude-sonnet-4-5')
    expect(wrapper.text()).toContain('Effort: high')
    expect(wrapper.text()).toContain('主配置')
    expect(wrapper.get('.workspace-chip').text()).toContain('选择工作区')
    expect(wrapper.find('textarea').attributes('placeholder')).toContain('先选择一个工作区')
  })

  it('clears the composer immediately and restores it when opening fails', async () => {
    let resolveOpen: (response: Response) => void = () => {}
    const openResponse = new Promise<Response>((resolve) => {
      resolveOpen = resolve
    })
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.startsWith('/api/workspaces')) {
          return makeResponse(listing)
        }
        if (url.startsWith('/api/chat/sessions')) {
          return openResponse
        }
        return makeResponse([makeProfile()])
      }),
    )
    const wrapper = mountView()
    await flushPromises()

    const pinia = (wrapper.vm as unknown as { $pinia: ReturnType<typeof createPinia> }).$pinia
    useWorkspacesStore(pinia).current = '/home/dev/project'
    await nextTick()
    await wrapper.get('textarea').setValue('hello')
    await wrapper.get('[aria-label="发送"]').trigger('click')

    expect((wrapper.get('textarea').element as HTMLTextAreaElement).value).toBe('')
    expect(wrapper.get('[aria-label="正在发送"]').attributes('disabled')).toBeDefined()

    resolveOpen({
      ok: false,
      status: 400,
      json: () => Promise.resolve({ code: 'chat_cwd_invalid', message: 'bad cwd' }),
    } as unknown as Response)
    await vi.waitFor(() => {
      expect((wrapper.get('textarea').element as HTMLTextAreaElement).value).toBe('hello')
    })
  })

  it('opens the workspace picker and lists directories', async () => {
    const calls = installFetch(true)
    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('.chat-empty button').trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('选择工作区')
    expect(wrapper.text()).toContain('project')
    expect(calls.some((url) => url.startsWith('/api/workspaces'))).toBe(true)
  })

  it('restores a resumed conversation and shows the original profile snapshot', async () => {
    window.sessionStorage.setItem(
      'patchbay.active-chat',
      JSON.stringify({ sessionId: 's1', historyId: 'h1' }),
    )
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url === '/api/chat/sessions/s1') {
          return makeResponse({
            session_id: 's1',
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
            profile_snapshot: {
              name: '主配置',
              base_url: 'https://api.example.com',
              model: 'claude-sonnet-4-5',
              effort: 'high',
            },
          })
        }
        if (url === '/api/history/h1') {
          return makeResponse({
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
        if (url.startsWith('/api/workspaces')) {
          return makeResponse(listing)
        }
        return makeResponse([makeProfile()])
      }),
    )
    const wrapper = mountView()
    await flushPromises()
    await vi.waitFor(() => expect(wrapper.text()).toContain('已恢复'))

    expect(wrapper.text()).toContain('2026-11-28 的会话')
    expect(wrapper.text()).toContain('原配置：主配置')
    expect(wrapper.text()).toContain('claude-sonnet-4-5')
    expect(wrapper.find('textarea').attributes('disabled')).toBeUndefined()
  })

  it('shows a waiting state until the first assistant stream event', async () => {
    let streamController: ReadableStreamDefaultController<Uint8Array> | null = null
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.startsWith('/api/workspaces')) {
          return makeResponse(listing)
        }
        if (url === '/api/chat/sessions') {
          return makeResponse({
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
          })
        }
        if (url.endsWith('/turns')) {
          const body = new ReadableStream<Uint8Array>({
            start(controller) {
              streamController = controller
            },
          })
          return { ok: true, status: 200, body } as unknown as Response
        }
        return makeResponse([makeProfile()])
      }),
    )
    const wrapper = mountView()
    await flushPromises()

    const pinia = (wrapper.vm as unknown as { $pinia: ReturnType<typeof createPinia> }).$pinia
    useWorkspacesStore(pinia).current = '/home/dev/project'
    await nextTick()
    await wrapper.get('textarea').setValue('hello')
    await wrapper.get('[aria-label="发送"]').trigger('click')

    await vi.waitFor(() => expect(wrapper.text()).toContain('正在思考'))
    streamController!.enqueue(
      new TextEncoder().encode(
        'data: {"type":"assistant_delta","seq":1,"text":"hi"}\n\n',
      ),
    )
    await vi.waitFor(() => expect(wrapper.text()).not.toContain('正在思考'))
    streamController!.enqueue(
      new TextEncoder().encode(
        'data: {"type":"turn_end","seq":2,"reason":"completed"}\n\n',
      ),
    )
    streamController!.close()
    await flushPromises()
  })

  it('keeps an empty turn error inline and retries without duplicating the user message', async () => {
    let turns = 0
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.startsWith('/api/workspaces')) {
          return makeResponse(listing)
        }
        if (url === '/api/chat/sessions') {
          return makeResponse({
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
          })
        }
        if (url.endsWith('/turns')) {
          turns += 1
          if (turns === 1) {
            return makeErrorResponse(
              { code: 'upstream_unavailable', message: '服务暂时不可用' },
              503,
            )
          }
          return {
            ok: true,
            status: 200,
            body: new ReadableStream<Uint8Array>({
              start(controller) {
                controller.enqueue(
                  new TextEncoder().encode(
                    'data: {"type":"assistant_delta","seq":1,"text":"恢复成功"}\n\n',
                  ),
                )
                controller.enqueue(
                  new TextEncoder().encode(
                    'data: {"type":"turn_end","seq":2,"reason":"completed"}\n\n',
                  ),
                )
                controller.close()
              },
            }),
          } as unknown as Response
        }
        return makeResponse([makeProfile()])
      }),
    )
    const wrapper = mountView()
    await flushPromises()

    const pinia = (wrapper.vm as unknown as { $pinia: ReturnType<typeof createPinia> }).$pinia
    useWorkspacesStore(pinia).current = '/home/dev/project'
    await nextTick()
    await wrapper.get('textarea').setValue('hello')
    await wrapper.get('[aria-label="发送"]').trigger('click')

    await vi.waitFor(() => expect(wrapper.text()).toContain('服务暂时不可用'))
    expect(wrapper.findAll('[role="alert"]')).toHaveLength(1)
    expect(wrapper.get('[role="alert"]').find('button').exists()).toBe(true)
    expect(wrapper.text().match(/hello/g)).toHaveLength(1)

    await wrapper.get('[role="alert"] button').trigger('click')
    await vi.waitFor(() => expect(wrapper.text()).toContain('恢复成功'))

    expect(wrapper.text().match(/hello/g)).toHaveLength(1)
    expect(wrapper.find('[role="alert"]').exists()).toBe(false)
  })

  it('keeps partial assistant output on failure without offering a retry', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.startsWith('/api/workspaces')) {
          return makeResponse(listing)
        }
        if (url === '/api/chat/sessions') {
          return makeResponse({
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
          })
        }
        if (url.endsWith('/turns')) {
          return {
            ok: true,
            status: 200,
            body: new ReadableStream<Uint8Array>({
              start(controller) {
                controller.enqueue(
                  new TextEncoder().encode(
                    'data: {"type":"assistant_delta","seq":1,"text":"部分回复"}\n\n',
                  ),
                )
                controller.close()
              },
            }),
          } as unknown as Response
        }
        return makeResponse([makeProfile()])
      }),
    )
    const wrapper = mountView()
    await flushPromises()

    const pinia = (wrapper.vm as unknown as { $pinia: ReturnType<typeof createPinia> }).$pinia
    useWorkspacesStore(pinia).current = '/home/dev/project'
    await nextTick()
    await wrapper.get('textarea').setValue('hello')
    await wrapper.get('[aria-label="发送"]').trigger('click')

    await vi.waitFor(() => expect(wrapper.text()).toContain('连接中断'))
    expect(wrapper.text()).toContain('部分回复')
    expect(wrapper.findAll('[role="alert"]')).toHaveLength(1)
    expect(wrapper.findAll('button').filter((button) => button.text() === '重试')).toHaveLength(0)
  })

  it('shows a non-retryable error for a failed turn with partial output', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.startsWith('/api/workspaces')) {
          return makeResponse(listing)
        }
        if (url === '/api/chat/sessions') {
          return makeResponse({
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
          })
        }
        if (url.endsWith('/turns')) {
          return {
            ok: true,
            status: 200,
            body: new ReadableStream<Uint8Array>({
              start(controller) {
                controller.enqueue(
                  new TextEncoder().encode(
                    'data: {"type":"assistant_delta","seq":1,"text":"部分回复"}\n\n',
                  ),
                )
                controller.enqueue(
                  new TextEncoder().encode(
                    'data: {"type":"turn_end","seq":2,"reason":"failed"}\n\n',
                  ),
                )
                controller.close()
              },
            }),
          } as unknown as Response
        }
        return makeResponse([makeProfile()])
      }),
    )
    const wrapper = mountView()
    await flushPromises()

    const pinia = (wrapper.vm as unknown as { $pinia: ReturnType<typeof createPinia> }).$pinia
    useWorkspacesStore(pinia).current = '/home/dev/project'
    await nextTick()
    await wrapper.get('textarea').setValue('hello')
    await wrapper.get('[aria-label="发送"]').trigger('click')

    await vi.waitFor(() => expect(wrapper.text()).toContain('部分回复'))
    expect(wrapper.find('[role="alert"]').exists()).toBe(true)
    expect(wrapper.find('[role="alert"]').text()).toContain('本轮未能完成')
    expect(wrapper.findAll('button').filter((button) => button.text() === '重试')).toHaveLength(0)
  })

  it('keeps the config action beside an unauthorized turn error', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.startsWith('/api/workspaces')) {
          return makeResponse(listing)
        }
        if (url === '/api/chat/sessions') {
          return makeResponse({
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
          })
        }
        if (url.endsWith('/turns')) {
          return makeErrorResponse(
            { code: 'unauthorized', message: 'token expired' },
            401,
          )
        }
        return makeResponse([makeProfile()])
      }),
    )
    const wrapper = mountView()
    await flushPromises()

    const pinia = (wrapper.vm as unknown as { $pinia: ReturnType<typeof createPinia> }).$pinia
    useWorkspacesStore(pinia).current = '/home/dev/project'
    await nextTick()
    await wrapper.get('textarea').setValue('hello')
    await wrapper.get('[aria-label="发送"]').trigger('click')

    await vi.waitFor(() => expect(wrapper.text()).toContain('需要本地访问令牌'))
    const turnAlert = wrapper.get('[role="alert"]')
    expect(turnAlert.text()).toContain('打开配置')
    expect(turnAlert.text()).toContain('重试')
  })

  it('offers a new conversation instead of retrying a closed session', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.startsWith('/api/workspaces')) {
          return makeResponse(listing)
        }
        if (url === '/api/chat/sessions') {
          return makeResponse({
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
          })
        }
        if (url.endsWith('/turns')) {
          return makeErrorResponse(
            { code: 'chat_session_not_found', message: 'missing' },
            404,
          )
        }
        return makeResponse([makeProfile()])
      }),
    )
    const wrapper = mountView()
    await flushPromises()

    const pinia = (wrapper.vm as unknown as { $pinia: ReturnType<typeof createPinia> }).$pinia
    useWorkspacesStore(pinia).current = '/home/dev/project'
    await nextTick()
    await wrapper.get('textarea').setValue('hello')
    await wrapper.get('[aria-label="发送"]').trigger('click')

    await vi.waitFor(() => expect(wrapper.text()).toContain('新建对话'))
    expect(wrapper.findAll('[role="alert"]')).toHaveLength(1)
    expect(wrapper.get('[role="alert"]').find('button').text()).toBe('新建对话')
    expect(wrapper.findAll('button').filter((button) => button.text() === '重试')).toHaveLength(0)
  })
})
