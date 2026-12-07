import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { requestJson } from '../api/client'
import { getLocalToken, setLocalToken } from '../api/profiles'
import { clearUnauthorized, isUnauthorized } from '../api/session'
import TokenGate from '../components/shell/TokenGate.vue'

describe('token gate', () => {
  beforeEach(() => {
    setLocalToken(null)
    clearUnauthorized()
    window.sessionStorage.clear()
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    setLocalToken(null)
    clearUnauthorized()
    window.sessionStorage.clear()
  })

  it('asks for a token instead of submitting an empty one', async () => {
    const wrapper = mount(TokenGate)

    await wrapper.get('[data-testid="token-submit"]').trigger('click')

    expect(wrapper.get('[data-testid="token-gate-error"]').text()).toContain('runtime.json')
    expect(wrapper.emitted('unlock')).toBeUndefined()
    expect(getLocalToken()).toBeNull()
  })

  it('stores the pasted token and unlocks the shell', async () => {
    const wrapper = mount(TokenGate)

    await wrapper.get('[data-testid="token-input"]').setValue('  pasted-token  ')
    await wrapper.get('[data-testid="token-submit"]').trigger('click')

    expect(getLocalToken()).toBe('pasted-token')
    expect(wrapper.emitted('unlock')).toHaveLength(1)
  })

  it('drops a stale token when the backend answers 401', async () => {
    setLocalToken('stale-token')
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => {
        return new Response(JSON.stringify({ code: 'unauthorized', message: '缺少或无效的本地访问令牌' }), {
          status: 401,
          headers: { 'Content-Type': 'application/json' },
        })
      }),
    )

    await expect(requestJson('/api/ports')).rejects.toThrow('缺少或无效的本地访问令牌')

    expect(isUnauthorized()).toBe(true)
    expect(getLocalToken()).toBeNull()
    expect(window.sessionStorage.getItem('patchbay.local-token')).toBeNull()
  })
})
