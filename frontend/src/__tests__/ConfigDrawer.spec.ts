import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia } from 'pinia'
import { flushPromises, mount } from '@vue/test-utils'

import ConfigDrawer from '../components/config/ConfigDrawer.vue'
import { setLocalToken, type Profile } from '../api/profiles'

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
    expect(wrapper.find('[data-testid="config-master-detail"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="config-empty"]').exists()).toBe(true)
  })

  it('emits close from the dialog close button', async () => {
    const wrapper = mount(ConfigDrawer, { global: { plugins: [createPinia()] } })
    await flushPromises()

    await wrapper.get('button[aria-label="关闭"]').trigger('click')

    expect(wrapper.emitted('close')).toHaveLength(1)
  })

  it('asks to discard dirty edits before closing', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => makeResponse([makeProfile()])))
    const wrapper = mount(ConfigDrawer, { global: { plugins: [createPinia()] } })
    await flushPromises()

    await wrapper.find('[data-testid="edit-profile"]').trigger('click')
    await wrapper.find('[data-testid="field-name"]').setValue('未保存的修改')
    await wrapper.get('button[aria-label="关闭"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="confirm-discard"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('放弃未保存的修改？')
    expect(wrapper.emitted('close')).toBeUndefined()
  })
})
