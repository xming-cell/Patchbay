import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { nextTick } from 'vue'
import { flushPromises, mount } from '@vue/test-utils'

import AiView from '../views/AiView.vue'
import { setLocalToken, type Profile } from '../api/profiles'
import { useShellStore } from '../stores/shell'
import { useWorkspacesStore } from '../stores/workspaces'

function makeResponse(body: unknown): Response {
  return {
    ok: true,
    status: 200,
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
  return mount(AiView, { global: { plugins: [pinia] } })
}

describe('AiView', () => {
  beforeEach(() => {
    setLocalToken('test-token')
  })

  afterEach(() => {
    setLocalToken(null)
    vi.unstubAllGlobals()
  })

  it('shows the unconfigured empty state and disables the composer', async () => {
    installFetch(false)
    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.text()).toContain('还没有默认配置')
    expect(wrapper.text()).toContain('先添加一份配置并设为默认')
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

  it('opens the config drawer from the empty state', async () => {
    installFetch(false)
    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('.chat-empty button').trigger('click')

    expect(useShellStore().configOpen).toBe(true)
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
})
