import { describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { mount } from '@vue/test-utils'

import NavRail from '../components/shell/NavRail.vue'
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
})
