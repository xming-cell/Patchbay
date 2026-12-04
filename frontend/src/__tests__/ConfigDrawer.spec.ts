import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia } from 'pinia'
import { flushPromises, mount } from '@vue/test-utils'

import ConfigDrawer from '../components/config/ConfigDrawer.vue'
import { setLocalToken } from '../api/profiles'

function makeResponse(body: unknown): Response {
  return {
    ok: true,
    status: 200,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

describe('ConfigDrawer', () => {
  beforeEach(() => {
    setLocalToken('test-token')
    vi.stubGlobal('fetch', vi.fn(async () => makeResponse([])))
  })

  afterEach(() => {
    setLocalToken(null)
    vi.unstubAllGlobals()
  })

  it('renders the config view inside a config-sized dialog', async () => {
    const wrapper = mount(ConfigDrawer, { global: { plugins: [createPinia()] } })
    await flushPromises()

    expect(wrapper.find('[role="dialog"]').exists()).toBe(true)
    expect(wrapper.find('.dialog-config').exists()).toBe(true)
    expect(wrapper.text()).toContain('还没有配置')
    expect(wrapper.find('#default-profile-select').exists()).toBe(true)
  })

  it('emits close from the dialog close button', async () => {
    const wrapper = mount(ConfigDrawer, { global: { plugins: [createPinia()] } })
    await flushPromises()

    await wrapper.get('button[aria-label="关闭"]').trigger('click')

    expect(wrapper.emitted('close')).toHaveLength(1)
  })
})
