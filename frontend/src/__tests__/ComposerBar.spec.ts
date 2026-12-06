import { afterEach, describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { defineComponent, nextTick } from 'vue'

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

  it('opens the file picker and inserts the picked path at the caret', async () => {
    const wrapper = mount(ComposerBar, {
      props: { modelValue: 'hello', canSend: true, workspace: '/work/app' },
      attachTo: document.body,
      global: {
        stubs: {
          FilePicker: defineComponent({
            name: 'FilePicker',
            props: { open: Boolean, root: String },
            emits: ['pick', 'close'],
            template:
              '<button v-if="open" class="stub-pick" @click="$emit(\'pick\', \'src/a.ts\')">pick</button>',
          }),
        },
      },
    })
    const textarea = wrapper.get('textarea').element as HTMLTextAreaElement
    textarea.setSelectionRange(5, 5)

    await wrapper.get('button[title="插入 @ 文件引用"]').trigger('click')
    await wrapper.get('.stub-pick').trigger('click')
    await nextTick()

    expect(wrapper.emitted('update:modelValue')?.[0]).toEqual(['hello@src/a.ts '])
    expect(document.activeElement).toBe(textarea)
  })

  it('disables the reference button without a workspace', () => {
    const wrapper = mount(ComposerBar, {
      props: { modelValue: '', canSend: true },
    })

    expect(wrapper.get('button[title="插入 @ 文件引用"]').attributes('disabled')).toBeDefined()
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
