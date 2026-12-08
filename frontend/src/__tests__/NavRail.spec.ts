import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'

import NavRail from '../components/shell/NavRail.vue'
import { setLocalToken } from '../api/profiles'
import { useShellStore } from '../stores/shell'

const Blank = { template: '<div />' }

async function mountRail() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/ai', component: Blank },
      { path: '/env', component: Blank },
      { path: '/ports', component: Blank },
      { path: '/packages', component: Blank },
      { path: '/tool-config', component: Blank },
    ],
  })
  await router.push('/ai')
  await router.isReady()

  const pinia = createPinia()
  setActivePinia(pinia)
  const wrapper = mount(NavRail, { global: { plugins: [pinia, router] } })
  return { wrapper, router }
}

describe('NavRail', () => {
  afterEach(() => {
    setLocalToken(null)
    vi.unstubAllGlobals()
  })

  it('starts collapsed, expands, and exposes navigation links', async () => {
    const { wrapper } = await mountRail()

    const rail = wrapper.get('.rail')
    expect(rail.classes()).not.toContain('expanded')
    expect(wrapper.get('button[aria-label="展开导航"]').attributes('aria-expanded')).toBe('false')

    await wrapper.get('button[aria-label="展开导航"]').trigger('click')

    expect(rail.classes()).toContain('expanded')
    expect(wrapper.get('button[aria-label="收起导航"]').attributes('aria-expanded')).toBe('true')
    expect(wrapper.findAll('.rail-nav a').map((link) => link.attributes('href'))).toEqual([
      '/ai',
      '/env',
      '/ports',
      '/packages',
      '/tool-config',
    ])
  })

  it('opens the settings drawer from the bottom action', async () => {
    const { wrapper } = await mountRail()

    await wrapper.get('button[aria-label="设置"]').trigger('click')

    expect(useShellStore().settingsOpen).toBe(true)
  })

  it('asks for confirmation from the rail and posts shutdown', async () => {
    setLocalToken('test-token')
    const fetchMock = vi.fn<(input: RequestInfo | URL, init?: RequestInit) => Promise<Response>>(
      async () =>
        ({
          ok: true,
          status: 200,
          json: () => Promise.resolve({ status: 'shutting_down' }),
        }) as unknown as Response,
    )
    vi.stubGlobal('fetch', fetchMock)

    const { wrapper } = await mountRail()

    await wrapper.get('[data-testid="quit-app"]').trigger('click')
    await nextTick()

    expect(wrapper.get('[data-testid="quit-dialog"]').text()).toContain('进行中的对话会中断')

    await wrapper.get('[data-testid="quit-confirm"]').trigger('click')
    await flushPromises()

    expect(fetchMock).toHaveBeenCalledTimes(1)
    const [url, init] = fetchMock.mock.calls[0] ?? []
    expect(url).toBe('/api/app/shutdown')
    expect(init?.method).toBe('POST')
    const headers = init?.headers as Record<string, string>
    expect(headers.Authorization).toBe('Bearer test-token')
  })
})
