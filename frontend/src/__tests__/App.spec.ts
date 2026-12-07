import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia } from 'pinia'
import { flushPromises, mount } from '@vue/test-utils'

import App from '../App.vue'
import router from '../router'
import { setLocalToken } from '../api/profiles'

function makeResponse(body: unknown): Response {
  return {
    ok: true,
    status: 200,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

describe('App shell', () => {
  beforeEach(() => {
    setLocalToken('test-token')
    vi.stubGlobal('fetch', vi.fn(async () => makeResponse([])))
  })

  afterEach(() => {
    setLocalToken(null)
    vi.unstubAllGlobals()
  })

  it('renders the AI workspace at /ai', async () => {
    await router.push('/ai')
    await router.isReady()

    const wrapper = mount(App, { global: { plugins: [createPinia(), router] } })
    await flushPromises()

    expect(wrapper.find('.shell').exists()).toBe(true)
    expect(wrapper.find('.rail').exists()).toBe(true)
    expect(wrapper.text()).toContain('Claude Code')
    expect(wrapper.find('[data-testid="onboarding-wizard"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('先配好一份 AI 配置')
    expect(wrapper.find('textarea').attributes('disabled')).toBeDefined()

    wrapper.unmount()
  })

  it('redirects /config to /ai', async () => {
    await router.push('/config')

    expect(router.currentRoute.value.path).toBe('/ai')
  })
})
