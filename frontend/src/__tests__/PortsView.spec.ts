import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { nextTick } from 'vue'

import PortsView from '../views/PortsView.vue'
import { setLocalToken } from '../api/profiles'
import type { PortRow, PortsSnapshot } from '../api/ports'

function makeResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

function row(overrides: Partial<PortRow> = {}): PortRow {
  return {
    port: 3000,
    protocol: 'tcp',
    family: 'ipv4',
    address: '0.0.0.0',
    pid: 4242,
    process_name: 'node',
    cmdline: 'node server.js',
    exe: '/usr/bin/node',
    username: 'dev',
    ppid: 4100,
    parent_name: 'zsh',
    create_time: 1700000000,
    connections: 3,
    is_patchbay: false,
    is_self: false,
    is_wsl_relay: false,
    wsl: null,
    restricted: false,
    risk_level: 'safe',
    risk_reason: '',
    ...overrides,
  }
}

function snapshot(rows: PortRow[]): PortsSnapshot {
  return {
    supported: true,
    platform: 'linux',
    generated_at: '2026-12-07T08:30:00Z',
    rows,
  }
}

function installFetch(response: () => Response): ReturnType<typeof vi.fn> {
  const fetchMock = vi.fn<() => Promise<Response>>(async () => response())
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

function mountView() {
  return mount(PortsView)
}

describe('PortsView', () => {
  beforeEach(() => {
    setLocalToken('test-token')
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    setLocalToken(null)
  })

  it('shows a skeleton first, then the six-column table with IPv6 in brackets', async () => {
    const rows = [
      row(),
      row({ port: 3000, family: 'ipv6', address: '::', pid: 4243 }),
      row({ port: 5432, process_name: 'postgres', cmdline: 'postgres -D data' }),
    ]
    let resolveFetch: (value: Response) => void = () => undefined
    const pending = new Promise<Response>((resolve) => {
      resolveFetch = resolve
    })
    vi.stubGlobal('fetch', vi.fn(() => pending))

    const wrapper = mountView()
    await nextTick()
    expect(wrapper.find('[data-testid="ports-skeleton"]').exists()).toBe(true)

    resolveFetch(makeResponse(snapshot(rows)))
    await flushPromises()

    expect(wrapper.find('[data-testid="ports-skeleton"]').exists()).toBe(false)
    const headers = wrapper.findAll('th').map((cell) => cell.text())
    expect(headers).toEqual(['端口', '协议', '地址', 'PID', '进程', '命令行'])
    expect(wrapper.findAll('[data-testid="port-row"]')).toHaveLength(3)
    expect(wrapper.text()).toContain('[::]')
    expect(wrapper.text()).toContain('postgres')
    expect(wrapper.find('[data-testid="ports-refreshed-at"]').text()).toContain('上次刷新')

    const dots = wrapper.findAll('[data-testid="port-status-dot"]')
    expect(dots).toHaveLength(3)
    for (const dot of dots) {
      expect(dot.attributes('data-state')).toBe('pass')
      expect(dot.attributes('title')).toBe('进程信息可读')
    }
  })

  it('shows WSL distro source and keeps WSL warning visible', async () => {
    installFetch(() =>
      makeResponse({
        supported: true,
        platform: 'win32',
        generated_at: '2026-12-12T08:30:00Z',
        warnings: ['读取 WSL Debian 端口失败，已继续显示其它来源'],
        rows: [
          row({ source: 'wsl', distro: 'Ubuntu-24.04', pid: 1070, process_name: 'dsh' }),
        ],
      }),
    )

    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.text()).toContain('WSL: Ubuntu-24.04')
    expect(wrapper.text()).toContain('读取 WSL Debian 端口失败')
  })

  it('maps the three risk levels onto pass, warn and fail dots', async () => {
    installFetch(() =>
      makeResponse(
        snapshot([
          row({ port: 3000, risk_level: 'safe', risk_reason: '当前用户可结束' }),
          row({ port: 8080, pid: 5000, risk_level: 'caution', risk_reason: '常见服务端口，结束前请确认' }),
          row({ port: 445, pid: 4, risk_level: 'blocked', risk_reason: '系统进程不可结束' }),
        ]),
      ),
    )

    const wrapper = mountView()
    await flushPromises()

    const dots = wrapper.findAll('[data-testid="port-status-dot"]')
    expect(dots.map((dot) => dot.attributes('data-state'))).toEqual(['pass', 'warn', 'fail'])
    expect(dots.map((dot) => dot.attributes('title'))).toEqual([
      '当前用户可结束',
      '常见服务端口，结束前请确认',
      '系统进程不可结束',
    ])
  })

  it('marks restricted rows with a warn dot and a 受限 badge', async () => {
    installFetch(() =>
      makeResponse(
        snapshot([
          row({
            port: 445,
            pid: null,
            process_name: '',
            cmdline: '',
            exe: '',
            username: '',
            ppid: null,
            parent_name: '',
            restricted: true,
            risk_level: 'caution',
            risk_reason: '进程信息受限，结束前请确认',
          }),
        ]),
      ),
    )

    const wrapper = mountView()
    await flushPromises()

    const tableRow = wrapper.get('[data-testid="port-row"]')
    const dot = tableRow.get('[data-testid="port-status-dot"]')
    expect(dot.attributes('data-state')).toBe('warn')
    expect(dot.attributes('title')).toBe('进程信息受限，结束前请确认')
    const badge = tableRow.get('[data-testid="restricted-badge"]')
    expect(badge.text()).toBe('受限')
    expect(tableRow.text()).toContain('—')
  })

  it('routes a self row to the quit dialog and posts shutdown', async () => {
    const fetchMock = vi
      .fn<(input: RequestInfo | URL, init?: RequestInit) => Promise<Response>>()
      .mockResolvedValueOnce(
        makeResponse(
          snapshot([
            row({
              port: 17420,
              pid: 900,
              is_patchbay: true,
              is_self: true,
              risk_level: 'blocked',
              risk_reason: 'Patchbay 自身端口，请用「退出并释放」',
            }),
          ]),
        ),
      )
      .mockResolvedValueOnce(makeResponse({ status: 'shutting_down' }))
    vi.stubGlobal('fetch', fetchMock)

    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('[data-testid="port-row"]').trigger('click')
    await nextTick()

    const action = wrapper.get('[data-testid="kill-process"]')
    expect(action.text()).toBe('退出并释放')
    expect(action.attributes('disabled')).toBeUndefined()

    await action.trigger('click')
    await nextTick()

    expect(wrapper.find('[data-testid="kill-confirm"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="quit-dialog"]').exists()).toBe(true)
    expect(wrapper.get('[data-testid="quit-dialog"]').text()).toContain('进行中的对话会中断')
    expect(wrapper.text()).toContain('退出并释放端口 17420')

    await wrapper.get('[data-testid="quit-confirm"]').trigger('click')
    await flushPromises()

    expect(fetchMock.mock.calls[1]?.[0]).toBe('/api/app/shutdown')
    expect(fetchMock.mock.calls[1]?.[1]?.method).toBe('POST')
  })

  it('shows the WSL app in the table and kills the inner pid', async () => {
    const relay = row({
      port: 3080,
      pid: 5150,
      process_name: 'wslrelay.exe',
      cmdline: '',
      exe: 'C:/Windows/System32/wslrelay.exe',
      is_wsl_relay: true,
      wsl: {
        distro: 'Ubuntu-24.04',
        pid: 1070,
        name: 'dsh',
        cmdline: 'node /home/dev/.npm-global/bin/dsh --port 3080',
        exe: '/usr/local/bin/node',
        username: 'dev',
      },
      risk_level: 'safe',
      risk_reason: '当前用户可结束',
    })
    const fetchMock = vi
      .fn<(input: RequestInfo | URL, init?: RequestInit) => Promise<Response>>()
      .mockResolvedValueOnce(makeResponse(snapshot([relay])))
      .mockResolvedValueOnce(
        makeResponse({ distro: 'Ubuntu-24.04', pid: 1070, killed: true }),
      )
      .mockResolvedValueOnce(makeResponse(snapshot([])))
    vi.stubGlobal('fetch', fetchMock)

    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.text()).toContain('WSL: Ubuntu-24.04 · dsh')

    await wrapper.get('[data-testid="port-row"]').trigger('click')
    await nextTick()

    const drawer = wrapper.get('[data-testid="port-drawer-wsl"]')
    expect(drawer.text()).toContain('Ubuntu-24.04')
    expect(wrapper.get('[data-testid="port-drawer-wsl-pid"]').text()).toBe('1070')
    expect(wrapper.get('[data-testid="port-drawer-wsl-user"]').text()).toBe('dev')

    await wrapper.get('[data-testid="kill-process"]').trigger('click')
    await nextTick()

    const warning = wrapper.get('[data-testid="kill-confirm-warning"]')
    expect(warning.text()).toContain('DSH 会话会断开')
    expect(warning.text()).toContain('Ubuntu-24.04')
    expect(wrapper.text()).toContain('在 WSL 内结束进程？')

    await wrapper.get('[data-testid="kill-confirm-yes"]').trigger('click')
    await flushPromises()

    const killCall = fetchMock.mock.calls[1]
    expect(killCall?.[0]).toBe('/api/ports/wsl-kill')
    expect(JSON.parse(String(killCall?.[1]?.body))).toEqual({
      distro: 'Ubuntu-24.04',
      pid: 1070,
      port: 3080,
    })
    expect(wrapper.get('[data-testid="kill-notice"]').text()).toContain('已在 WSL（Ubuntu-24.04）内结束 PID 1070')
  })

  it('disables WSL killing when the inner app is unknown', async () => {
    installFetch(() =>
      makeResponse(
        snapshot([
          row({
            port: 3080,
            pid: 5150,
            process_name: 'wslrelay.exe',
            is_wsl_relay: true,
            wsl: null,
            risk_level: 'caution',
            risk_reason: 'WSL 内应用未识别，请在 WSL 内手动结束',
          }),
        ]),
      ),
    )

    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.text()).toContain('WSL · 未识别')

    await wrapper.get('[data-testid="port-row"]').trigger('click')
    await nextTick()

    expect(wrapper.get('[data-testid="kill-process"]').attributes('disabled')).toBeDefined()
    expect(wrapper.get('[data-testid="wsl-unknown-note"]').text()).toContain('WSL 内应用未识别')
  })

  it('keeps full process name and command line in titles while cells stay single-line', async () => {
    const processName = 'node-with-a-very-long-name-that-would-be-truncated'
    const cmdline =
      '/usr/bin/node --inspect=0.0.0.0:9229 /very/long/path/to/server.js --flag=value "quoted arg"'
    installFetch(() => makeResponse(snapshot([row({ process_name: processName, cmdline })])))

    const wrapper = mountView()
    await flushPromises()

    const processCell = wrapper.get('.process-name')
    expect(processCell.text()).toBe(processName)
    expect(processCell.attributes('title')).toBe(processName)

    const cmdlineCell = wrapper.get('[data-testid="port-cmdline"]')
    expect(cmdlineCell.text()).toBe(cmdline)
    expect(cmdlineCell.attributes('title')).toBe(cmdline)
  })

  it('filters by search and protocol without dropping loaded data', async () => {
    installFetch(() =>
      makeResponse(
        snapshot([
          row(),
          row({ port: 5353, protocol: 'udp', pid: 777, process_name: 'avahi', cmdline: 'avahi-daemon' }),
          row({ port: 5432, pid: 888, process_name: 'postgres', cmdline: 'postgres -D data' }),
        ]),
      ),
    )

    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('[data-testid="ports-search"]').setValue('777')
    expect(wrapper.findAll('[data-testid="port-row"]')).toHaveLength(1)
    expect(wrapper.text()).toContain('avahi')

    await wrapper.get('[data-testid="ports-search"]').setValue('')
    await wrapper.get('[data-testid="protocol-udp"]').trigger('click')
    expect(wrapper.findAll('[data-testid="port-row"]')).toHaveLength(1)
    expect(wrapper.text()).toContain('5353')

    await wrapper.get('[data-testid="protocol-all"]').trigger('click')
    expect(wrapper.findAll('[data-testid="port-row"]')).toHaveLength(3)
  })

  it('distinguishes no-match from a machine with no listening ports', async () => {
    installFetch(() => makeResponse(snapshot([row()])))

    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('[data-testid="ports-search"]').setValue('nothing-matches')
    expect(wrapper.find('[data-testid="ports-no-match"]').text()).toContain('没有匹配的端口')

    await wrapper.get('[data-testid="clear-filters"]').trigger('click')
    expect(wrapper.findAll('[data-testid="port-row"]')).toHaveLength(1)

    vi.unstubAllGlobals()
    installFetch(() => makeResponse(snapshot([])))
    const empty = mountView()
    await flushPromises()
    expect(empty.find('[data-testid="ports-empty"]').text()).toContain('没有发现监听端口')
  })

  it('keeps an error banner for unauthorized responses and retries', async () => {
    const fetchMock = vi.fn<() => Promise<Response>>()
      .mockResolvedValueOnce(
        makeResponse({ code: 'unauthorized', message: '未授权的本地请求' }, 401),
      )
      .mockResolvedValueOnce(makeResponse(snapshot([row()])))
    vi.stubGlobal('fetch', fetchMock)

    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.find('[data-testid="ports-error"]').text()).toContain('未授权的本地请求')
    expect(wrapper.find('[data-testid="ports-table"]').exists()).toBe(false)

    await wrapper.get('[data-testid="retry-ports"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="ports-error"]').exists()).toBe(false)
    expect(wrapper.findAll('[data-testid="port-row"]')).toHaveLength(1)
  })

  it('disables refresh while a request is in flight', async () => {
    let resolveSecond: (value: Response) => void = () => undefined
    const second = new Promise<Response>((resolve) => {
      resolveSecond = resolve
    })
    const fetchMock = vi.fn<() => Promise<Response>>()
      .mockResolvedValueOnce(makeResponse(snapshot([row()])))
      .mockReturnValueOnce(second)
    vi.stubGlobal('fetch', fetchMock)

    const wrapper = mountView()
    await flushPromises()

    const refresh = wrapper.get('[data-testid="refresh-ports"]')
    await refresh.trigger('click')
    expect(refresh.attributes('disabled')).toBeDefined()

    resolveSecond(makeResponse(snapshot([row({ port: 4000 })])))
    await flushPromises()
    expect(wrapper.text()).toContain('4000')
    expect(refresh.attributes('disabled')).toBeUndefined()
  })

  it('opens a drawer with path, parent and command line and closes it with Escape', async () => {
    installFetch(() => makeResponse(snapshot([row()])))

    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.find('[data-testid="port-drawer"]').exists()).toBe(false)

    await wrapper.get('[data-testid="port-row"]').trigger('click')
    await nextTick()

    const drawer = wrapper.get('[data-testid="port-drawer"]')
    expect(drawer.text()).toContain('/usr/bin/node')
    expect(wrapper.get('[data-testid="port-drawer-exe"]').text()).toBe('/usr/bin/node')
    expect(wrapper.get('[data-testid="port-drawer-parent"]').text()).toContain('zsh')
    expect(wrapper.get('[data-testid="port-drawer-cmdline"]').text()).toBe('node server.js')
    expect(wrapper.get('[data-testid="port-drawer-connections"]').text()).toBe('3')
    expect(wrapper.get('[data-testid="kill-process"]').attributes('disabled')).toBeUndefined()

    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await nextTick()
    await nextTick()

    expect(wrapper.find('[data-testid="port-drawer"]').exists()).toBe(false)
  })

  it('disables killing a blocked row inside the drawer', async () => {
    installFetch(() =>
      makeResponse(
        snapshot([
          row({ port: 445, pid: 4, risk_level: 'blocked', risk_reason: '系统进程不可结束' }),
        ]),
      ),
    )

    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('[data-testid="port-row"]').trigger('click')
    await nextTick()

    expect(wrapper.get('[data-testid="kill-process"]').attributes('disabled')).toBeDefined()
    expect(wrapper.get('[data-testid="kill-blocked-note"]').text()).toContain('系统进程不可结束')
  })

  it('shows process name, PID, command line and path before asking to confirm', async () => {
    const fetchMock = installFetch(() => makeResponse(snapshot([row()])))

    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('[data-testid="port-row"]').trigger('click')
    await nextTick()
    await wrapper.get('[data-testid="kill-process"]').trigger('click')

    const confirm = wrapper.get('[data-testid="kill-confirm"]')
    expect(confirm.text()).toContain('node')
    expect(confirm.text()).toContain('4242')
    expect(confirm.text()).toContain('/usr/bin/node')
    expect(wrapper.get('[data-testid="kill-confirm-cmdline"]').text()).toBe('node server.js')

    await wrapper.get('[data-testid="kill-confirm-no"]').trigger('click')
    expect(wrapper.find('[data-testid="kill-confirm"]').exists()).toBe(false)
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(wrapper.find('[data-testid="port-drawer"]').exists()).toBe(true)
  })

  it('posts the kill request, closes the drawer and reloads the list', async () => {
    const fetchMock = vi
      .fn<(input: RequestInfo | URL, init?: RequestInit) => Promise<Response>>()
      .mockResolvedValueOnce(makeResponse(snapshot([row()])))
      .mockResolvedValueOnce(makeResponse({ pid: 4242, killed: true }))
      .mockResolvedValueOnce(
        makeResponse(
          snapshot([
            row({ port: 5432, pid: 888, process_name: 'postgres', cmdline: 'postgres -D data' }),
          ]),
        ),
      )
    vi.stubGlobal('fetch', fetchMock)

    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('[data-testid="port-row"]').trigger('click')
    await nextTick()
    await wrapper.get('[data-testid="kill-process"]').trigger('click')
    await wrapper.get('[data-testid="kill-confirm-yes"]').trigger('click')
    await flushPromises()

    const secondCall = fetchMock.mock.calls[1]
    expect(secondCall?.[0]).toBe('/api/ports/kill')
    expect(secondCall?.[1]?.method).toBe('POST')
    expect(JSON.parse(String(secondCall?.[1]?.body))).toEqual({ pid: 4242, create_time: 1700000000 })

    expect(wrapper.find('[data-testid="kill-confirm"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="port-drawer"]').exists()).toBe(false)
    expect(wrapper.get('[data-testid="kill-notice"]').text()).toContain('已结束 PID 4242')
    expect(wrapper.text()).toContain('5432')
    expect(wrapper.text()).not.toContain('node server.js')
  })

  it('keeps the drawer open and reports the backend message when killing is refused', async () => {
    const fetchMock = vi
      .fn<() => Promise<Response>>()
      .mockResolvedValueOnce(makeResponse(snapshot([row({ risk_level: 'caution' })])))
      .mockResolvedValueOnce(
        makeResponse({ code: 'port_process_blocked', message: '系统进程不可结束' }, 403),
      )
    vi.stubGlobal('fetch', fetchMock)

    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('[data-testid="port-row"]').trigger('click')
    await nextTick()
    await wrapper.get('[data-testid="kill-process"]').trigger('click')
    await wrapper.get('[data-testid="kill-confirm-yes"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="kill-confirm"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="port-drawer"]').exists()).toBe(true)
    expect(wrapper.get('[data-testid="kill-error"]').text()).toContain('系统进程不可结束')
    expect(wrapper.findAll('[data-testid="port-row"]')).toHaveLength(1)
  })

  it('closes the drawer when the selected row is filtered out', async () => {
    installFetch(() =>
      makeResponse(
        snapshot([
          row(),
          row({ port: 5432, pid: 888, process_name: 'postgres', cmdline: 'postgres -D data' }),
        ]),
      ),
    )

    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('[data-testid="port-row"]').trigger('click')
    await nextTick()
    expect(wrapper.find('[data-testid="port-drawer"]').exists()).toBe(true)

    await wrapper.get('[data-testid="ports-search"]').setValue('5432')
    await nextTick()

    expect(wrapper.find('[data-testid="port-drawer"]').exists()).toBe(false)
  })

  it('disables both confirm buttons while the kill request is in flight', async () => {
    let resolveKill: (value: Response) => void = () => undefined
    const pendingKill = new Promise<Response>((resolve) => {
      resolveKill = resolve
    })
    const fetchMock = vi
      .fn<() => Promise<Response>>()
      .mockResolvedValueOnce(makeResponse(snapshot([row()])))
      .mockReturnValueOnce(pendingKill)
      .mockResolvedValueOnce(makeResponse(snapshot([])))
    vi.stubGlobal('fetch', fetchMock)

    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('[data-testid="port-row"]').trigger('click')
    await nextTick()
    await wrapper.get('[data-testid="kill-process"]').trigger('click')
    await wrapper.get('[data-testid="kill-confirm-yes"]').trigger('click')
    await nextTick()

    expect(wrapper.get('[data-testid="kill-confirm-yes"]').attributes('disabled')).toBeDefined()
    expect(wrapper.get('[data-testid="kill-confirm-no"]').attributes('disabled')).toBeDefined()

    resolveKill(makeResponse({ pid: 4242, killed: false }))
    await flushPromises()

    expect(wrapper.get('[data-testid="kill-notice"]').text()).toContain('已不存在')
    expect(wrapper.find('[data-testid="ports-empty"]').exists()).toBe(true)
  })
})
