import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'

import MarkdownBody from '../components/chat/MarkdownBody.vue'

describe('MarkdownBody', () => {
  it('renders markdown, strips scripts and hardens links', () => {
    const wrapper = mount(MarkdownBody, {
      props: {
        text: '# 标题\n\n**粗体**\n\n<script>alert(1)</script>\n\n[链接](https://example.com)',
      },
    })

    expect(wrapper.find('h1').text()).toBe('标题')
    expect(wrapper.find('strong').text()).toBe('粗体')
    expect(wrapper.find('script').exists()).toBe(false)
    expect(wrapper.html()).not.toContain('alert(1)')

    const link = wrapper.get('a')
    expect(link.attributes('target')).toBe('_blank')
    expect(link.attributes('rel')).toBe('noopener noreferrer')
  })
})
