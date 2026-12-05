import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia } from 'pinia'
import { flushPromises, mount } from '@vue/test-utils'

import SettingsDrawer from '../components/settings/SettingsDrawer.vue'
import { setLocalToken } from '../api/profiles'

interface FetchCall {
  url: string
  init?: RequestInit
}

let calls: FetchCall[] = []

function makeResponse(body: unknown): Response {
  return {
    ok: true,
    status: 200,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

function stubFetch(body: unknown): void {
  calls = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init?: RequestInit) => {
      calls.push({ url: String(url), init })
      return makeResponse(body)
    }),
  )
}

function mountDrawer() {
  return mount(SettingsDrawer, { global: { plugins: [createPinia()] } })
}

describe('SettingsDrawer', () => {
  beforeEach(() => {
    setLocalToken('test-token')
  })

  afterEach(() => {
    setLocalToken(null)
    vi.unstubAllGlobals()
  })

  it('hides the packaged section in a development build', async () => {
    stubFetch({ version: '0.1.0', packaged: false })

    const wrapper = mountDrawer()
    await flushPromises()

    expect(wrapper.text()).not.toContain('退出 Patchbay')
    expect(wrapper.text()).not.toContain('0.1.0')
  })

  it('shows the version and the quit button when packaged', async () => {
    stubFetch({ version: '0.1.0', packaged: true })

    const wrapper = mountDrawer()
    await flushPromises()

    expect(wrapper.text()).toContain('0.1.0')
    expect(wrapper.text()).toContain('退出 Patchbay')
  })

  it('asks the server to shut down with the bearer token', async () => {
    stubFetch({ version: '0.1.0', packaged: true })
    const wrapper = mountDrawer()
    await flushPromises()

    stubFetch({ status: 'shutting_down' })
    const quit = wrapper
      .findAll('button')
      .find((button) => button.text().includes('退出 Patchbay'))
    expect(quit).toBeDefined()
    await quit?.trigger('click')
    await flushPromises()

    expect(calls).toHaveLength(1)
    const [shutdownCall] = calls
    if (!shutdownCall) {
      throw new Error('expected a shutdown request')
    }
    expect(shutdownCall.url).toBe('/api/app/shutdown')
    expect(shutdownCall.init?.method).toBe('POST')
    const headers = shutdownCall.init?.headers as Record<string, string>
    expect(headers.Authorization).toBe('Bearer test-token')
  })
})
