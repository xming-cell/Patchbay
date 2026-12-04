import { afterEach, describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'

import ComposerBar from '../components/chat/ComposerBar.vue'

describe('ComposerBar', () => {
  afterEach(() => {
    document.body.innerHTML = ''
  })

  it('sends on Enter but not on Shift+Enter or during IME composition', async () => {
    const wrapper = mount(ComposerBar, {
      props: { modelValue: 'hello', canSend: true },
    })
    const textarea = wrapper.get('textarea')

    await textarea.trigger('keydown', { key: 'Enter' })
    expect(wrapper.emitted('send')).toHaveLength(1)

    await textarea.trigger('keydown', { key: 'Enter', shiftKey: true })
    await textarea.trigger('keydown', { key: 'Enter', isComposing: true })
    expect(wrapper.emitted('send')).toHaveLength(1)
  })

  it('inserts @ at the caret', async () => {
    const wrapper = mount(ComposerBar, {
      props: { modelValue: 'hello', canSend: true },
      attachTo: document.body,
    })
    const textarea = wrapper.get('textarea').element as HTMLTextAreaElement
    textarea.setSelectionRange(2, 2)

    await wrapper.get('button[title="在光标处插入 @ 文件引用"]').trigger('click')
    await nextTick()

    expect(wrapper.emitted('update:modelValue')?.[0]).toEqual(['he@llo'])
    expect(document.activeElement).toBe(textarea)
  })

  it('turns the send button into stop while streaming', async () => {
    const wrapper = mount(ComposerBar, {
      props: { modelValue: 'hello', canSend: true, streaming: true },
    })

    const stop = wrapper.get('button[aria-label="停止"]')
    await stop.trigger('click')
    expect(wrapper.emitted('stop')).toHaveLength(1)
    expect(wrapper.emitted('send')).toBeUndefined()
  })
})
