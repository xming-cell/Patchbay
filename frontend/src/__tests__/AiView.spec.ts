import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { flushPromises, mount } from '@vue/test-utils'

import AiView from '../views/AiView.vue'
import { setLocalToken, type Profile } from '../api/profiles'
import { useShellStore } from '../stores/shell'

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
    vi.stubGlobal('fetch', vi.fn(async () => makeResponse([])))
    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.text()).toContain('还没有默认配置')
    expect(wrapper.text()).toContain('先添加一份配置并设为默认')
    expect(wrapper.find('textarea').attributes('disabled')).toBeDefined()
    expect(wrapper.find('textarea').attributes('placeholder')).toContain('对话后端尚未接入')
    expect(wrapper.find('[aria-label="发送"]').attributes('disabled')).toBeDefined()
  })

  it('keeps the topbar inside the chat column', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => makeResponse([])))
    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.find('.ai > .topbar').exists()).toBe(false)
    expect(wrapper.find('.chat > .topbar').exists()).toBe(true)
    expect(wrapper.find('.ai-body > .tool-rail-desktop').exists()).toBe(true)
  })

  it('opens the config drawer from the empty state', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => makeResponse([])))
    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('.chat-empty button').trigger('click')

    expect(useShellStore().configOpen).toBe(true)
  })

  it('shows the default profile model and effort when configured', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => makeResponse([makeProfile()])))
    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.text()).toContain('对话后端尚未接入')
    expect(wrapper.text()).toContain('claude-sonnet-4-5')
    expect(wrapper.text()).toContain('Effort: high')
    expect(wrapper.text()).toContain('主配置')
  })
})
