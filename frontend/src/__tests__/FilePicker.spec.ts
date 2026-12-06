import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

import FilePicker from '../components/chat/FilePicker.vue'
import { setLocalToken } from '../api/profiles'

function response(body: unknown): Response {
  return {
    ok: true,
    status: 200,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

const root = {
  path: '/work/app',
  parent: '/work',
  entries: [
    { name: 'src', path: '/work/app/src', kind: 'dir' },
    { name: 'a.ts', path: '/work/app/a.ts', kind: 'file' },
    { name: 'README.md', path: '/work/app/README.md', kind: 'file' },
  ],
  shortcuts: [],
}

const src = {
  path: '/work/app/src',
  parent: '/work/app',
  entries: [{ name: 'b.ts', path: '/work/app/src/b.ts', kind: 'file' }],
  shortcuts: [],
}

function installFetch(): string[] {
  const calls: string[] = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      calls.push(url)
      if (url.includes(encodeURIComponent('/work/app/src'))) {
        return response(src)
      }
      return response(root)
    }),
  )
  return calls
}

function mountPicker() {
  return mount(FilePicker, {
    props: { open: true, root: '/work/app' },
  })
}

function entry(wrapper: ReturnType<typeof mountPicker>, name: string) {
  const found = wrapper
    .findAll('button.entry')
    .find((button) => button.text().includes(name))
  if (!found) {
    throw new Error('missing entry ' + name)
  }
  return found
}

describe('FilePicker', () => {
  beforeEach(() => {
    setLocalToken('test-token')
  })

  afterEach(() => {
    setLocalToken(null)
    vi.unstubAllGlobals()
  })

  it('lists directories and files and emits the path relative to the workspace root', async () => {
    const calls = installFetch()
    const wrapper = mountPicker()
    await flushPromises()

    expect(calls[0]).toContain('/api/workspaces?path=')
    expect(calls[0]).toContain('include_files=true')
    expect(wrapper.text()).toContain('src')
    expect(wrapper.text()).toContain('a.ts')

    const up = wrapper.get('button.entry-up')
    expect(up.attributes('disabled')).toBeDefined()

    await entry(wrapper, 'a.ts').trigger('click')

    expect(wrapper.emitted('pick')?.[0]).toEqual(['a.ts'])
    expect(wrapper.emitted('close')).toHaveLength(1)
  })

  it('descends into a directory and filters the current listing', async () => {
    const calls = installFetch()
    const wrapper = mountPicker()
    await flushPromises()

    await entry(wrapper, 'src').trigger('click')
    await flushPromises()

    expect(calls[1]).toContain(encodeURIComponent('/work/app/src'))
    expect(wrapper.text()).toContain('b.ts')
    expect(wrapper.get('button.entry-up').attributes('disabled')).toBeUndefined()

    await wrapper.get('input[aria-label="过滤文件"]').setValue('nope')
    expect(wrapper.findAll('button.entry:not(.entry-up)')).toHaveLength(0)
    expect(wrapper.text()).toContain('没有可引用的文件')
  })
})
