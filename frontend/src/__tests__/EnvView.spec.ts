import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

import EnvView from '../views/EnvView.vue'
import { setLocalToken } from '../api/profiles'
import type { EnvExport, EnvSnapshot } from '../api/env'

interface RecordedCall {
  path: string
  method: string
}

function makeResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

function record(input: RequestInfo | URL, init?: RequestInit): RecordedCall {
  const path =
    typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url
  return { path, method: init?.method ?? 'GET' }
}

const snapshot: EnvSnapshot = {
  supported: true,
  platform: 'win32',
  generated_at: '2026-12-03T00:00:00Z',
  scopes: [
    {
      scope: 'user',
      warnings: ['PATH 中有 1 个空条目已忽略'],
      variables: [
        { name: 'API_KEY', value: 'sk-l••••7890', is_secret: true, entries: [] },
        { name: 'EDITOR', value: 'vim', is_secret: false, entries: [] },
        {
          name: 'PATH',
          value: 'C:\\Windows;%SystemRoot%\\System32',
          is_secret: false,
          entries: [
            { raw: 'C:\\Windows', expanded: 'C:\\Windows' },
            { raw: '%SystemRoot%\\System32', expanded: 'C:\\Windows\\System32' },
          ],
        },
      ],
    },
    {
      scope: 'machine',
      warnings: [],
      variables: [{ name: 'SystemRoot', value: 'C:\\Windows', is_secret: false, entries: [] }],
    },
  ],
}

const exportPayload: EnvExport = {
  supported: true,
  exported_at: '2026-12-03T00:00:00Z',
  values_revealed: false,
  platform: 'win32',
  scopes: snapshot.scopes,
}

function installFetch(overrides: Record<string, unknown> = {}): RecordedCall[] {
  const calls: RecordedCall[] = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const call = record(input, init)
      calls.push(call)
      if (call.path.startsWith('/api/env/variable')) {
        return makeResponse({ name: 'API_KEY', value: 'sk-live-1234567890' })
      }
      if (call.path in overrides) {
        const value = overrides[call.path]
        if (typeof value === 'object' && value !== null && 'ok' in value) {
          return value as Response
        }
        return makeResponse(value)
      }
      if (call.path === '/api/env/export') {
        return makeResponse(exportPayload)
      }
      if (call.path === '/api/env/open-editor') {
        return makeResponse({ opened: true, fallback: false, message: '已打开' })
      }
      return makeResponse(snapshot)
    }),
  )
  return calls
}

function mountView() {
  return mount(EnvView)
}

describe('EnvView', () => {
  beforeEach(() => {
    setLocalToken('test-token')
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText: vi.fn<() => Promise<void>>(async () => undefined) },
    })
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
    setLocalToken(null)
  })

  it('loads both scopes with the user scope active and hides secret plaintext', async () => {
    const calls = installFetch()

    const wrapper = mountView()
    await flushPromises()

    expect(calls.some((call) => call.path === '/api/env')).toBe(true)
    const tabs = wrapper.findAll('[data-testid="scope-tab"]')
    expect(tabs).toHaveLength(2)
    expect(tabs[0]?.attributes('aria-selected')).toBe('true')
    expect(wrapper.text()).toContain('API_KEY')
    expect(wrapper.text()).toContain('sk-l••••7890')
    expect(wrapper.text()).not.toContain('sk-live-1234567890')
    expect(wrapper.text()).toContain('PATH 中有 1 个空条目已忽略')
  })

  it('keeps two WSL distros separately selectable', async () => {
    installFetch({
      '/api/env': {
        ...snapshot,
        scopes: [
          ...snapshot.scopes,
          {
            scope: 'wsl',
            source: 'wsl',
            distro: 'Ubuntu-24.04',
            warnings: [],
            variables: [{ name: 'EDITOR', value: 'vim', is_secret: false, entries: [] }],
          },
          {
            scope: 'wsl',
            source: 'wsl',
            distro: 'Debian',
            warnings: [],
            variables: [{ name: 'SHELL', value: 'bash', is_secret: false, entries: [] }],
          },
        ],
      },
    })

    const wrapper = mountView()
    await flushPromises()
    const tabs = wrapper.findAll('[data-testid="scope-tab"]')
    expect(tabs).toHaveLength(4)

    await tabs[3]?.trigger('click')

    expect(wrapper.text()).toContain('WSL: Debian')
    expect(wrapper.text()).toContain('SHELL')
    expect(wrapper.text()).not.toContain('EDITOR')
  })

  it('shows WSL distro source and keeps WSL warnings visible', async () => {
    installFetch({
      '/api/env': {
        ...snapshot,
        warnings: ['读取 WSL Debian 环境变量失败'],
        scopes: [
          ...snapshot.scopes,
          {
            scope: 'wsl',
            source: 'wsl',
            distro: 'Ubuntu-24.04',
            warnings: [],
            variables: [{ name: 'EDITOR', value: 'vim', is_secret: false, entries: [] }],
          },
        ],
      },
    })

    const wrapper = mountView()
    await flushPromises()
    await wrapper.findAll('[data-testid="scope-tab"]')[2]?.trigger('click')

    expect(wrapper.text()).toContain('WSL: Ubuntu-24.04')
    expect(wrapper.text()).toContain('读取 WSL Debian 环境变量失败')
  })

  it('switches to the machine scope', async () => {
    installFetch()
    const wrapper = mountView()
    await flushPromises()

    await wrapper.findAll('[data-testid="scope-tab"]')[1]?.trigger('click')

    expect(wrapper.text()).toContain('SystemRoot')
    expect(wrapper.text()).not.toContain('EDITOR')
  })

  it('filters variables by name', async () => {
    installFetch()
    const wrapper = mountView()
    await flushPromises()

    await wrapper.find('[data-testid="env-search"]').setValue('path')

    expect(wrapper.findAll('[data-testid="env-row"]')).toHaveLength(1)
    expect(wrapper.text()).toContain('PATH')
    expect(wrapper.text()).not.toContain('EDITOR')
  })

  it('reveals a secret only after asking the local API, then hides it again', async () => {
    const calls = installFetch()
    const wrapper = mountView()
    await flushPromises()

    await wrapper.find('[data-testid="toggle-reveal"]').trigger('click')
    await flushPromises()

    expect(calls.some((call) => call.path.startsWith('/api/env/variable'))).toBe(true)
    expect(wrapper.text()).toContain('sk-live-1234567890')
    expect(wrapper.find('[data-testid="toggle-reveal"]').text()).toBe('隐藏')

    await wrapper.find('[data-testid="toggle-reveal"]').trigger('click')
    expect(wrapper.text()).not.toContain('sk-live-1234567890')
    expect(wrapper.find('[data-testid="toggle-reveal"]').text()).toBe('显示')
  })

  it('copies the masked value, then the revealed value', async () => {
    installFetch()
    const wrapper = mountView()
    await flushPromises()
    const clipboard = navigator.clipboard.writeText as unknown as ReturnType<typeof vi.fn>

    await wrapper.findAll('[data-testid="copy-value"]')[0]?.trigger('click')
    expect(clipboard).toHaveBeenLastCalledWith('sk-l••••7890')

    await wrapper.find('[data-testid="toggle-reveal"]').trigger('click')
    await flushPromises()
    await wrapper.findAll('[data-testid="copy-value"]')[0]?.trigger('click')
    expect(clipboard).toHaveBeenLastCalledWith('sk-live-1234567890')
  })

  it('renders PATH as chips and shows the expanded entry on click', async () => {
    installFetch()
    const wrapper = mountView()
    await flushPromises()

    const chips = wrapper.findAll('[data-testid="path-chip"]')
    expect(chips).toHaveLength(2)
    await chips[1]?.trigger('click')

    expect(wrapper.find('[data-testid="path-detail"]').text()).toBe('C:\\Windows\\System32')
  })

  it('reports a successful native editor launch', async () => {
    installFetch()
    const wrapper = mountView()
    await flushPromises()

    await wrapper.find('[data-testid="open-editor"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="editor-message"]').text()).toContain('已打开')
    expect(wrapper.find('[data-testid="tutorial-dialog"]').exists()).toBe(false)
  })

  it('falls back to the tutorial when the editor cannot open', async () => {
    installFetch({
      '/api/env/open-editor': { opened: false, fallback: true, message: '系统对话框打不开' },
    })
    const wrapper = mountView()
    await flushPromises()

    await wrapper.find('[data-testid="open-editor"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="tutorial-dialog"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="tutorial-message"]').text()).toContain('系统对话框打不开')
  })

  it('opens the tutorial from the header button', async () => {
    installFetch()
    const wrapper = mountView()
    await flushPromises()

    await wrapper.find('[data-testid="open-tutorial"]').trigger('click')

    expect(wrapper.find('[data-testid="tutorial-dialog"]').exists()).toBe(true)
  })

  it('exports a masked JSON document instead of plaintext', async () => {
    const calls = installFetch()
    const createObjectURL = vi.fn<() => string>(() => 'blob:env')
    const revokeObjectURL = vi.fn<() => void>()
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: createObjectURL })
    Object.defineProperty(URL, 'revokeObjectURL', { configurable: true, value: revokeObjectURL })
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined)

    const wrapper = mountView()
    await flushPromises()
    await wrapper.find('[data-testid="export-env"]').trigger('click')
    await flushPromises()

    expect(calls.some((call) => call.path === '/api/env/export')).toBe(true)
    expect(createObjectURL).toHaveBeenCalledTimes(1)
    expect(click).toHaveBeenCalledTimes(1)
    expect(wrapper.find('[data-testid="editor-message"]').text()).toContain('打码')
  })

  it('explains an unsupported platform and still offers the tutorial', async () => {
    installFetch({
      '/api/env': { ...snapshot, supported: false, scopes: [] },
    })
    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.find('[data-testid="unsupported"]').exists()).toBe(true)
    expect(wrapper.findAll('[data-testid="scope-tab"]')).toHaveLength(0)
    expect(wrapper.text()).toContain('只在 Windows 上读取')
  })

  it('asks for the local token before loading', async () => {
    setLocalToken(null)
    const calls = installFetch()

    const wrapper = mountView()
    await flushPromises()

    expect(calls).toHaveLength(0)
    expect(wrapper.find('[data-testid="auth-panel"]').exists()).toBe(true)
  })

  it('shows an API error instead of an empty table', async () => {
    installFetch({
      '/api/env': makeResponse({ code: 'env_read_failed', message: '注册表读取失败' }, 500),
    })
    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.find('[data-testid="env-error"]').text()).toContain('注册表读取失败')
  })
})
