import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'

import ToolLogo from '../components/shell/ToolLogo.vue'

const tool = {
  id: 'claude_code',
  name: 'Claude Code',
  logo: '/missing-claude.svg',
  monogram: 'C',
}

describe('ToolLogo', () => {
  it('renders the logo and falls back to the monogram when it fails', async () => {
    const wrapper = mount(ToolLogo, { props: { tool, size: 'md' } })

    expect(wrapper.get('img').attributes('src')).toBe('/missing-claude.svg')
    expect(wrapper.get('img').attributes('alt')).toBe('Claude Code')

    await wrapper.get('img').trigger('error')

    expect(wrapper.find('img').exists()).toBe(false)
    const monogram = wrapper.get('[role="img"]')
    expect(monogram.text()).toBe('C')
    expect(monogram.attributes('aria-label')).toBe('Claude Code')
  })
})
