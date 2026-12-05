import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { bootstrapLocalToken, getLocalToken, setLocalToken } from '../api/profiles'

function visit(url: string): void {
  window.history.replaceState({}, '', url)
}

describe('local token bootstrap', () => {
  beforeEach(() => {
    setLocalToken(null)
    window.sessionStorage.clear()
    visit('/')
  })

  afterEach(() => {
    setLocalToken(null)
    window.sessionStorage.clear()
  })

  it('reads the token from the launcher fragment and URL-decodes it', () => {
    visit('/#token=a%2Bb%23c')

    bootstrapLocalToken()

    expect(getLocalToken()).toBe('a+b#c')
  })

  it('keeps the token after the router drops the fragment', () => {
    visit('/#token=tab-token')
    bootstrapLocalToken()

    visit('/ai')

    expect(window.location.hash).toBe('')
    expect(getLocalToken()).toBe('tab-token')
  })

  it('restores the token after a refresh in the same tab', async () => {
    visit('/#token=tab-token')
    bootstrapLocalToken()
    visit('/ai')

    vi.resetModules()
    const fresh = await import('../api/profiles')
    fresh.bootstrapLocalToken()

    expect(fresh.getLocalToken()).toBe('tab-token')
  })

  it('still accepts ?token= for the self-test page', () => {
    visit('/styleguide?token=query-token')

    bootstrapLocalToken()

    expect(getLocalToken()).toBe('query-token')
  })

  it('does nothing when neither the URL nor the tab has a token', () => {
    bootstrapLocalToken()

    expect(getLocalToken()).toBeNull()
  })
})
