import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { flushPromises, mount } from '@vue/test-utils'

import WorkspacePicker from '../components/chat/WorkspacePicker.vue'
import { setLocalToken } from '../api/profiles'
import { useWorkspacesStore } from '../stores/workspaces'

function response(body: unknown): Response {
  return {
    ok: true,
    status: 200,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

const home = {
  path: '/home/dev',
  parent: '/home',
  entries: [{ name: 'project', path: '/home/dev/project' }],
  shortcuts: [{ name: '主目录', path: '/home/dev' }],
}

function installFetch(): string[] {
  const calls: string[] = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      calls.push(url)
      if (url.includes('path=')) {
        return response({
          path: '/home/dev/project',
          parent: '/home/dev',
          entries: [],
          shortcuts: [],
        })
      }
      return response(home)
    }),
  )
  return calls
}

describe('WorkspacePicker', () => {
  beforeEach(() => {
    setLocalToken('test-token')
    setActivePinia(createPinia())
  })

  afterEach(() => {
    setLocalToken(null)
    vi.unstubAllGlobals()
  })

  it('browses from the home directory and chooses a folder', async () => {
    const calls = installFetch()
    const wrapper = mount(WorkspacePicker, { props: { open: true } })
    await flushPromises()

    expect(calls[0]).toBe('/api/workspaces')
    expect(wrapper.text()).toContain('project')

    await wrapper.get('.entry:not(.entry-up)').trigger('click')
    await flushPromises()
    expect(calls[1]).toContain(encodeURIComponent('/home/dev/project'))

    const confirm = wrapper
      .findAll('button')
      .find((button) => button.text() === '选择此文件夹')
    if (!confirm) {
      throw new Error('missing confirm button')
    }
    await confirm.trigger('click')

    expect(useWorkspacesStore().current).toBe('/home/dev/project')
    expect(wrapper.emitted('close')).toHaveLength(1)
  })
})
