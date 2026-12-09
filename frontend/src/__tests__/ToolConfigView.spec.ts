import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

import ToolConfigView from '../views/ToolConfigView.vue'
import { setLocalToken } from '../api/profiles'
import type { ToolConfigSnapshot, ToolConfigSource } from '../api/toolConfig'

function makeResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

function source(
  overrides: Partial<ToolConfigSource> & { id: string },
): ToolConfigSource {
  return {
    kind: 'machine',
    file_name: overrides.id + '.json',
    path: '/home/user/.claude/settings.json',
    display_path: '~/.claude/settings.json',
    state: 'missing',
    readonly: false,
    fields_count: null,
    content: null,
    raw_content: null,
    masked: false,
    truncated: false,
    size_bytes: null,
    error: null,
    note: null,
    ...overrides,
  }
}

function snapshot(sources: ToolConfigSource[]): ToolConfigSnapshot {
  return {
    generated_at: '2026-12-09T12:00:00Z',
    cwd: '/repo',
    cwd_source: 'current',
    tools: [{ id: 'claude-code', name: 'Claude Code', sources }],
  }
}

function defaultSources(): ToolConfigSource[] {
  return [
    source({
      id: 'machine-settings',
      kind: 'machine',
      file_name: 'settings.json',
      path: '/home/user/.claude/settings.json',
      display_path: '~/.claude/settings.json',
      state: 'parsed',
      fields_count: 1,
      content: { env: { ANTHROPIC_AUTH_TOKEN: '••••', ANTHROPIC_BASE_URL: 'https://example.test' } },
      raw_content: { env: { ANTHROPIC_AUTH_TOKEN: 'sk-live-secret', ANTHROPIC_BASE_URL: 'https://example.test' } },
      masked: true,
      size_bytes: 96,
    }),
    source({
      id: 'machine-config',
      kind: 'machine',
      file_name: '.claude.json',
      path: '/home/user/.claude.json',
      display_path: '~/.claude.json',
    }),
    source({
      id: 'project-settings',
      kind: 'project',
      file_name: 'settings.json',
      path: '/repo/.claude/settings.json',
      display_path: '/repo/.claude/settings.json',
      note: '跟随当前对话 cwd: /repo',
    }),
    source({
      id: 'cc-switch',
      kind: 'ccswitch',
      file_name: 'cc-switch.db',
      path: '/home/user/.cc-switch/cc-switch.db',
      display_path: '~/.cc-switch/cc-switch.db',
      state: 'parsed',
      readonly: true,
      note: '2 个 Claude provider',
    }),
  ]
}

function installFetch(responses: Response[]): ReturnType<typeof vi.fn> {
  const fetchMock = vi.fn<(input: RequestInfo | URL, init?: RequestInit) => Promise<Response>>()
  for (const response of responses) {
    fetchMock.mockResolvedValueOnce(response)
  }
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

describe('ToolConfigView', () => {
  beforeEach(() => {
    setLocalToken('test-token')
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    setLocalToken(null)
  })

  it('renders a read-only page with the four fixed sources in order', async () => {
    installFetch([makeResponse(snapshot(defaultSources()))])

    const wrapper = mount(ToolConfigView)
    await flushPromises()

    expect(wrapper.get('h1').text()).toBe('工具配置')
    expect(wrapper.get('.readonly-badge').text()).toBe('只读')
    expect(wrapper.findAll('[role="tab"]')).toHaveLength(1)
    expect(wrapper.get('[role="tab"]').text()).toBe('Claude Code')
    expect(wrapper.findAll('[data-testid="source-row"]')).toHaveLength(4)
    expect(
      wrapper.findAll('[data-testid="source-kind"]').map((item) => item.text()),
    ).toEqual(['本机', '本机', '项目', 'CC Switch'])
    expect(
      wrapper.findAll('[data-testid="source-state"]').map((item) => item.text()),
    ).toEqual(['已解析', '缺失', '缺失', '已解析'])
    expect(wrapper.text()).toContain('跟随当前对话 cwd: /repo')
    expect(wrapper.text()).toContain('2 个 Claude provider')
    expect(wrapper.text()).toContain('上次刷新')
    expect(wrapper.find('[data-testid="tool-config-table"]').exists()).toBe(true)
    const labels = wrapper.findAll('button').map((button) => button.text())
    expect(
      labels.some((label) =>
        ['保存', '写入', '编辑', '同步', '删除', '应用'].includes(label),
      ),
    ).toBe(false)
  })

  it('expands several rows inline and collapses only the clicked one', async () => {
    installFetch([makeResponse(snapshot(defaultSources()))])

    const wrapper = mount(ToolConfigView)
    await flushPromises()

    await wrapper.get('[data-testid="toggle-machine-settings"]').trigger('click')
    await wrapper.get('[data-testid="toggle-machine-config"]').trigger('click')
    expect(wrapper.find('[data-testid="detail-machine-settings"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="detail-machine-config"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="detail-cc-switch"]').exists()).toBe(false)

    await wrapper.get('[data-testid="toggle-machine-settings"]').trigger('click')
    expect(wrapper.find('[data-testid="detail-machine-settings"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="detail-machine-config"]').exists()).toBe(true)
  })

  it('masks sensitive values by default and reveals the raw content on demand', async () => {
    installFetch([makeResponse(snapshot(defaultSources()))])

    const wrapper = mount(ToolConfigView)
    await flushPromises()

    await wrapper.get('[data-testid="toggle-machine-settings"]').trigger('click')
    const detail = wrapper.get('[data-testid="detail-machine-settings"]')
    expect(detail.text()).toContain('••••')
    expect(detail.text()).not.toContain('sk-live-secret')
    expect(detail.text()).toContain('1 个字段')

    await wrapper.get('[data-testid="reveal-machine-settings"]').trigger('click')
    expect(wrapper.get('[data-testid="detail-machine-settings"]').text()).toContain(
      'sk-live-secret',
    )

    await wrapper.get('[data-testid="mask-machine-settings"]').trigger('click')
    expect(wrapper.get('[data-testid="detail-machine-settings"]').text()).not.toContain(
      'sk-live-secret',
    )
  })

  it('shows the cc-switch row as read-only without a JSON viewer', async () => {
    installFetch([makeResponse(snapshot(defaultSources()))])

    const wrapper = mount(ToolConfigView)
    await flushPromises()

    expect(wrapper.find('[data-testid="toggle-cc-switch"]').exists()).toBe(true)
    await wrapper.get('[data-testid="toggle-cc-switch"]').trigger('click')
    const detail = wrapper.get('[data-testid="detail-cc-switch"]')
    expect(detail.text()).toContain('/home/user/.cc-switch/cc-switch.db')
    expect(detail.text()).toContain('2 个 Claude provider')
    expect(detail.find('[data-testid="json-viewer"]').exists()).toBe(false)
  })

  it('marks a single failed row as danger and shows the error text when expanded', async () => {
    const sources = defaultSources()
    sources[1] = source({
      id: 'machine-config',
      kind: 'machine',
      file_name: '.claude.json',
      path: '/home/user/.claude.json',
      display_path: '~/.claude.json',
      state: 'error',
      error: '第 3 行第 5 列 处 JSON 无效',
    })
    installFetch([makeResponse(snapshot(sources))])

    const wrapper = mount(ToolConfigView)
    await flushPromises()

    const rows = wrapper.findAll('[data-testid="source-row"]')
    expect(rows[1]?.attributes('data-state')).toBe('error')
    expect(wrapper.find('[data-testid="tool-config-degraded"]').exists()).toBe(false)

    await wrapper.get('[data-testid="toggle-machine-config"]').trigger('click')
    expect(wrapper.get('[data-testid="source-error"]').text()).toContain('JSON 无效')
  })

  it('shows a page-level banner when every source failed and reloads on retry', async () => {
    const failed = defaultSources().map((item) => ({ ...item, state: 'error' as const, error: '密码错误' }))
    const fetchMock = installFetch([
      makeResponse(snapshot(failed)),
      makeResponse(snapshot(defaultSources())),
    ])

    const wrapper = mount(ToolConfigView)
    await flushPromises()

    const banner = wrapper.get('[data-testid="tool-config-degraded"]')
    expect(banner.text()).toContain('所有配置来源都没有读到')

    await banner.get('button').trigger('click')
    await flushPromises()

    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(wrapper.find('[data-testid="tool-config-degraded"]').exists()).toBe(false)
  })

  it('shows the empty state when the tool has no sources', async () => {
    installFetch([makeResponse(snapshot([]))])

    const wrapper = mount(ToolConfigView)
    await flushPromises()

    expect(wrapper.get('[data-testid="tool-config-empty"]').text()).toContain(
      '这个工具还没有可读的配置来源',
    )
    expect(wrapper.find('[data-testid="tool-config-table"]').exists()).toBe(false)
  })

  it('reports a request failure and retries it', async () => {
    const fetchMock = installFetch([
      makeResponse({ code: 'internal_error', message: '服务暂时不可用' }, 500),
      makeResponse(snapshot(defaultSources())),
    ])

    const wrapper = mount(ToolConfigView)
    await flushPromises()

    expect(wrapper.get('[data-testid="tool-config-error"]').text()).toContain('服务暂时不可用')
    await wrapper.get('[data-testid="tool-config-error"] button').trigger('click')
    await flushPromises()

    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(wrapper.find('[data-testid="tool-config-error"]').exists()).toBe(false)
    expect(wrapper.findAll('[data-testid="source-row"]')).toHaveLength(4)
  })

  it('copies the absolute path of a row', async () => {
    const writeText = vi.fn<(text: string) => Promise<void>>().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText },
      configurable: true,
    })
    installFetch([makeResponse(snapshot(defaultSources()))])

    const wrapper = mount(ToolConfigView)
    await flushPromises()

    await wrapper.get('[data-testid="copy-path-machine-settings"]').trigger('click')
    await flushPromises()

    expect(writeText).toHaveBeenCalledWith('/home/user/.claude/settings.json')
    expect(wrapper.get('[data-testid="copy-path-machine-settings"]').text()).toBe('已复制')
  })
})
