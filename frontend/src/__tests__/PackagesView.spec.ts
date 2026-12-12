import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

import PackagesView from '../views/PackagesView.vue'
import { setLocalToken } from '../api/profiles'
import type {
  PackageEcosystem,
  PackageManager,
  PackageManagerStatus,
  PackagesSnapshot,
} from '../api/packages'

function makeResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

function status(
  manager: PackageManager,
  state: PackageManagerStatus['state'] = 'available',
): PackageManagerStatus {
  return {
    manager,
    state,
    message: state === 'error' ? '读取超时，请重试' : state === 'not_installed' ? '未安装' : '',
  }
}

function snapshot(overrides: {
  nodeManagers?: PackageManagerStatus[]
  nodePackages?: PackagesSnapshot['ecosystems'][number]['packages']
} = {}): PackagesSnapshot {
  const definitions: Array<[PackageEcosystem, PackageManager[]]> = [
    ['node', ['npm', 'pnpm', 'yarn']],
    ['python', ['pip', 'uv']],
    ['windows', ['winget', 'scoop']],
    ['rust', ['cargo']],
    ['go', ['go']],
  ]
  return {
    generated_at: '2026-12-08T12:00:00Z',
    cached: false,
    ecosystems: definitions.map(([ecosystem, managers]) => ({
      ecosystem,
      managers:
        ecosystem === 'node' && overrides.nodeManagers
          ? overrides.nodeManagers
          : managers.map((manager) => status(manager)),
      packages:
        ecosystem === 'node' && overrides.nodePackages
          ? overrides.nodePackages
          : ecosystem === 'node'
            ? [
                {
                  name: 'typescript',
                  version: '5.7.2',
                  manager: 'npm',
                  install_location: '/home/user/npm/typescript',
                },
                {
                  name: 'eslint',
                  version: '9.1.0',
                  manager: 'pnpm',
                  install_location: '/home/user/pnpm/eslint',
                },
              ]
            : [],
    })),
  }
}

function installFetch(
  responses: Response[],
): ReturnType<typeof vi.fn> {
  const fetchMock = vi.fn<(input: RequestInfo | URL, init?: RequestInit) => Promise<Response>>()
  for (const response of responses) {
    fetchMock.mockResolvedValueOnce(response)
  }
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

describe('PackagesView', () => {
  beforeEach(() => {
    setLocalToken('test-token')
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    setLocalToken(null)
  })

  it('shows the five ecosystems, manager statuses and read-only package rows', async () => {
    installFetch([makeResponse(snapshot())])

    const wrapper = mount(PackagesView)
    await flushPromises()

    expect(wrapper.get('h1').text()).toBe('全局包')
    expect(wrapper.get('.readonly-badge').text()).toBe('只读')
    expect(wrapper.findAll('[role="tab"]')).toHaveLength(5)
    expect(wrapper.findAll('[data-testid="package-row"]')).toHaveLength(2)
    expect(wrapper.text()).toContain('typescript')
    expect(wrapper.text()).toContain('/home/user/npm/typescript')
    const buttons = wrapper.findAll('button').map((button) => button.text())
    expect(buttons.some((label) => label === '安装' || label === '卸载' || label === '升级')).toBe(
      false,
    )
    expect(wrapper.text()).toContain('npm')
    expect(wrapper.text()).toContain('上次刷新')
  })

  it('shows WSL package source and warning without removing Windows rows', async () => {
    const payload = snapshot()
    payload.ecosystems.push({
      ecosystem: 'node',
      source: 'wsl',
      distro: 'Ubuntu-24.04',
      managers: [status('npm')],
      packages: [
        {
          name: 'typescript',
          version: '5.7.2',
          manager: 'npm',
          install_location: '/wsl/typescript',
          source: 'wsl',
          distro: 'Ubuntu-24.04',
        },
      ],
    } as (typeof payload.ecosystems)[number])
    payload.warnings = ['读取 WSL Debian 全局包失败']
    installFetch([makeResponse(payload)])

    const wrapper = mount(PackagesView)
    await flushPromises()

    expect(wrapper.text()).toContain('WSL: Ubuntu-24.04')
    expect(wrapper.text()).toContain('读取 WSL Debian 全局包失败')
  })

  it('filters visible packages by manager and all searchable fields', async () => {
    installFetch([makeResponse(snapshot())])

    const wrapper = mount(PackagesView)
    await flushPromises()
    await wrapper.get('input[type="search"]').setValue('pnpm')

    expect(wrapper.findAll('[data-testid="package-row"]')).toHaveLength(1)
    expect(wrapper.text()).toContain('eslint')
    expect(wrapper.text()).not.toContain('typescript')

    await wrapper.get('input[type="search"]').setValue('')
    await wrapper.get('[aria-label="管理器筛选"]')
      .findAll('button')
      .find((button) => button.text() === 'npm')
      ?.trigger('click')

    expect(wrapper.findAll('[data-testid="package-row"]')).toHaveLength(1)
    expect(wrapper.text()).toContain('typescript')
    expect(wrapper.text()).not.toContain('eslint')
  })

  it('copies package name and install location', async () => {
    const writeText = vi.fn<(value: string) => Promise<void>>().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText },
    })
    installFetch([makeResponse(snapshot())])

    const wrapper = mount(PackagesView)
    await flushPromises()
    await wrapper.get('[data-testid="copy-package-name"]').trigger('click')
    await wrapper.get('[data-testid="copy-package-location"]').trigger('click')

    expect(writeText).toHaveBeenNthCalledWith(1, 'typescript')
    expect(writeText).toHaveBeenNthCalledWith(2, '/home/user/npm/typescript')
  })

  it('shows manager-local errors and retries only the failed manager', async () => {
    const failed = snapshot({
      nodeManagers: [status('npm'), status('pnpm', 'error'), status('yarn')],
      nodePackages: [
        {
          name: 'typescript',
          version: '5.7.2',
          manager: 'npm',
          install_location: '/npm/typescript',
        },
      ],
    })
    const recovered = snapshot({
      nodePackages: [
        {
          name: 'typescript',
          version: '5.7.2',
          manager: 'npm',
          install_location: '/npm/typescript',
        },
        {
          name: 'eslint',
          version: '9.1.0',
          manager: 'pnpm',
          install_location: '/pnpm/eslint',
        },
      ],
    })
    const fetchMock = installFetch([makeResponse(failed), makeResponse(recovered)])

    const wrapper = mount(PackagesView)
    await flushPromises()
    expect(wrapper.get('[data-testid="manager-status-pnpm"]').text()).toContain('读取失败')

    await wrapper.get('[data-testid="retry-manager-pnpm"]').trigger('click')
    await flushPromises()

    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(String(fetchMock.mock.calls[1]?.[0])).toContain('retry_manager=pnpm')
    expect(wrapper.text()).toContain('eslint')
    expect(wrapper.text()).toContain('typescript')
  })

  it('shows checked-manager empty state and distinguishes a no-match state', async () => {
    installFetch([makeResponse(snapshot({ nodePackages: [] })), makeResponse(snapshot())])

    const wrapper = mount(PackagesView)
    await flushPromises()
    expect(wrapper.get('[data-testid="packages-empty"]').text()).toContain('已检查：npm、pnpm、yarn')

    const withPackages = mount(PackagesView)
    await flushPromises()
    await withPackages.get('input[type="search"]').setValue('missing')
    expect(withPackages.get('[data-testid="packages-no-match"]').text()).toContain(
      '没有匹配的全局包',
    )
  })
})
