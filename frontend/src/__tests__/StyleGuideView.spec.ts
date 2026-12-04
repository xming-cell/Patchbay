import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'

import StyleGuideView from '../views/StyleGuideView.vue'

describe('StyleGuideView', () => {
  it('documents tokens, controls, and status dots', () => {
    const wrapper = mount(StyleGuideView)

    expect(wrapper.get('h1').text()).toBe('样式指南')
    expect(wrapper.findAll('.swatch-card')).toHaveLength(10)
    expect(wrapper.text()).toContain('--accent')
    expect(wrapper.text()).toContain('主要按钮')
    expect(wrapper.text()).toContain('危险按钮')
    expect(wrapper.text()).toContain('地址不能为空')
    expect(wrapper.findAll('.status-dot')).toHaveLength(4)
    expect(wrapper.findAll('.radius-item')).toHaveLength(4)
    expect(wrapper.text()).toContain('--r-pill')
  })
})
