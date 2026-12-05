import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'

import HistoryView from '../views/HistoryView.vue'
import { setLocalToken } from '../api/profiles'
import { useChatStore } from '../stores/chat'

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

const profile = {
  name: '主配置',
  base_url: 'https://api.example.com',
  model: 'claude-sonnet-4-5',
  effort: 'high' as const,
}

const summary = {
  id: 'h1',
  title: 'Fix login',
  created_at: '2026-11-28T10:00:00Z',
  updated_at: '2026-11-28T10:05:00Z',
  tool_id: 'claude_code',
  profile_id: 'p1',
  profile,
  cwd: '/home/dev/project',
  status: 'closed' as const,
  archived: false,
  cli_version: '2.1.332',
  total_cost_usd: 0.02,
  message_count: 2,
  resumable: true,
}

const detail = {
  ...summary,
  cli_session_id: 'cli-1',
  messages: [
    {
      kind: 'user' as const,
      text: 'hello',
      tool_name: null,
      tool_input: null,
      tool_result: null,
      tool_is_error: false,
      tool_use_id: null,
    },
    {
      kind: 'assistant' as const,
      text: 'hi',
      tool_name: null,
      tool_input: null,
      tool_result: null,
      tool_is_error: false,
      tool_use_id: null,
    },
  ],
  turn_count: 1,
}

const resumedSession = {
  session_id: 's2',
  profile_id: 'p1',
  cwd: '/home/dev/project',
  state: 'open',
  cli_session_id: 'cli-1',
  total_cost_usd: 0.02,
  model: 'claude-sonnet-4-5',
  effort: 'high',
  history_id: 'h1',
  resumed: true,
  profile_name: '主配置',
  profile_snapshot: profile,
}

function listResponse(items: unknown[]): Response {
  return jsonResponse({ items, total: items.length, limit: 50, offset: 0 })
}

function makeRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/history', component: HistoryView },
      { path: '/ai', component: { template: '<div>ai</div>' } },
    ],
  })
}

async function mountView() {
  const pinia = createPinia()
  setActivePinia(pinia)
  const router = makeRouter()
  await router.push('/history')
  await router.isReady()
  const wrapper = mount(HistoryView, { global: { plugins: [pinia, router] } })
  await flushPromises()
  return { wrapper, router }
}

describe('HistoryView', () => {
  beforeEach(() => {
    setLocalToken('test-token')
    window.sessionStorage.clear()
  })

  afterEach(() => {
    setLocalToken(null)
    vi.unstubAllGlobals()
  })

  it('shows an empty state when there is no history', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => listResponse([])),
    )
    const { wrapper } = await mountView()
    expect(wrapper.text()).toContain('还没有历史对话')
  })

  it('renders the selected conversation as a read-only replay', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.startsWith('/api/history?')) {
          return listResponse([summary])
        }
        if (url === '/api/history/h1') {
          return jsonResponse(detail)
        }
        return jsonResponse({}, 404)
      }),
    )
    const { wrapper } = await mountView()
    expect(wrapper.text()).toContain('Fix login')

    await wrapper.get('.row-select').trigger('click')
    await flushPromises()

    expect(wrapper.get('.replay').text()).toContain('hello')
    expect(wrapper.get('.replay').text()).toContain('hi')
    expect(wrapper.get('.replay').text()).toContain('继续此对话')
  })

  it('continues a conversation and navigates back to the chat', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        if (url.startsWith('/api/history?')) {
          return listResponse([summary])
        }
        if (url === '/api/history/h1') {
          return jsonResponse(detail)
        }
        if (url === '/api/chat/sessions' && init?.method === 'POST') {
          return jsonResponse(resumedSession, 201)
        }
        return jsonResponse({}, 404)
      }),
    )
    const { wrapper, router } = await mountView()
    await wrapper.get('.row-resume').trigger('click')
    await flushPromises()

    expect(useChatStore().historyId).toBe('h1')
    expect(router.currentRoute.value.path).toBe('/ai')
  })
})
