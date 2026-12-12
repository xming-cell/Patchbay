import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { createPinia } from 'pinia'
import { flushPromises, mount } from '@vue/test-utils'

import ConfigView from '../views/ConfigView.vue'
import {
  setLocalToken,
  type CcSwitchPreview,
  type DoctorCheck,
  type DoctorReport,
  type Profile,
} from '../api/profiles'

interface RecordedCall {
  path: string
  method: string
  body: Record<string, unknown> | null
}

function makeResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

function record(input: RequestInfo | URL, init?: RequestInit): RecordedCall {
  const path =
    typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url
  return {
    path,
    method: init?.method ?? 'GET',
    body: typeof init?.body === 'string' ? (JSON.parse(init.body) as Record<string, unknown>) : null,
  }
}

function makeProfile(overrides: Partial<Profile> = {}): Profile {
  return {
    id: 'p1',
    tool_id: 'claude_code',
    name: '主配置',
    base_url: 'https://api.example.com/v1',
    auth_kind: 'auth_token',
    model_map: {
      main: 'claude-sonnet-4-5',
      opus: null,
      sonnet: null,
      haiku: null,
      fable: null,
      small_fast: null,
      subagent: null,
    },
    effort: 'high',
    model_settings: {},
    extra_env: {},
    source: 'manual',
    source_id: null,
    is_default: true,
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
    has_secret: true,
    ...overrides,
  }
}

function makeReport(overall: 'pass' | 'fail', checks: DoctorCheck[]): DoctorReport {
  return {
    profile_id: 'p1',
    checks,
    overall,
    error: null,
    started_at: '2026-01-01T00:00:00Z',
    finished_at: '2026-01-01T00:00:01Z',
    model_requests: 4,
  }
}

const passChecks: DoctorCheck[] = [
  { name: 'dialogue', status: 'pass', detail: null, latency_ms: 120 },
  { name: 'streaming', status: 'pass', detail: null, latency_ms: 80 },
  { name: 'tool_use', status: 'pass', detail: null, latency_ms: 90 },
  { name: 'protection', status: 'pass', detail: null, latency_ms: 40 },
]

function mountView() {
  return mount(ConfigView, { global: { plugins: [createPinia()] } })
}

describe('ConfigView', () => {
  beforeEach(() => {
    setLocalToken('test-token')
  })

  afterEach(() => {
    setLocalToken(null)
    vi.unstubAllGlobals()
  })

  it('lists profiles with default radio, source badge and doctor state', async () => {
    const profiles = [
      makeProfile(),
      makeProfile({
        id: 'p2',
        name: '备用',
        is_default: false,
        has_secret: false,
        source: 'ccswitch',
        source_id: 'cc-1',
      }),
    ]
    const calls: RecordedCall[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        calls.push(record(input, init))
        return makeResponse(profiles)
      }),
    )

    const wrapper = mountView()
    await flushPromises()

    expect(calls).toHaveLength(1)
    expect(calls[0]?.path).toBe('/api/profiles')
    expect(calls[0]?.method).toBe('GET')
    const rows = wrapper.findAll('[data-testid="profile-row"]')
    expect(rows).toHaveLength(2)
    expect(wrapper.text()).toContain('主配置')
    expect(wrapper.text()).toContain('备用')
    expect(wrapper.text()).toContain('CC Switch')
    expect(wrapper.text()).toContain('已保存 token')
    expect(wrapper.text()).toContain('token 缺失')
    expect(wrapper.text()).toContain('未测试')
    expect(wrapper.find('[data-testid="default-star-p1"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="default-star-p1"]').attributes('aria-pressed')).toBe('true')
    expect(wrapper.find('#default-profile-select').exists()).toBe(false)
  })

  it('shows the no-default state without a default star', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => makeResponse([makeProfile({ is_default: false })])),
    )

    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.text()).toContain('默认：未选择')
    expect(wrapper.find('[data-testid="default-star-p1"]').attributes('aria-pressed')).toBe('false')
  })

  it('creates a profile, sends the token once and never renders it', async () => {
    const calls: RecordedCall[] = []
    const created = makeProfile({ id: 'p9', name: '新配置', is_default: false, has_secret: true })
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        calls.push(record(input, init))
        if (init?.method === 'POST') {
          return makeResponse(created)
        }
        return makeResponse([])
      }),
    )

    const wrapper = mountView()
    await flushPromises()

    await wrapper.find('[data-testid="create-profile"]').trigger('click')
    await wrapper.find('[data-testid="field-name"]').setValue('新配置')
    await wrapper.find('[data-testid="field-base-url"]').setValue('https://new.example.com/v1')
    await wrapper.find('[data-testid="field-model"]').setValue('claude-opus-4-1')
    await wrapper.find('[data-testid="field-secret"]').setValue('sk-live-secret')
    await wrapper.find('[data-testid="profile-editor"]').trigger('submit')
    await flushPromises()

    const post = calls.find((call) => call.method === 'POST')
    expect(post).toBeDefined()
    expect(post?.path).toBe('/api/profiles')
    expect(post?.body?.name).toBe('新配置')
    expect(post?.body?.secret).toBe('sk-live-secret')
    expect(post?.body?.model_map).toEqual({
      main: 'claude-opus-4-1',
      opus: null,
      sonnet: null,
      haiku: null,
      fable: null,
      small_fast: null,
      subagent: null,
    })
    expect(wrapper.find('[data-testid="profile-editor"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('新配置')
    expect(wrapper.text()).not.toContain('sk-live-secret')
  })

  it('follows the auth kind with the credential label and hides it for none', async () => {
    const calls: RecordedCall[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const call = record(input, init)
        calls.push(call)
        if (call.method === 'POST') {
          return makeResponse(makeProfile({ id: 'p9' }))
        }
        return makeResponse([])
      }),
    )

    const wrapper = mountView()
    await flushPromises()

    await wrapper.find('[data-testid="create-profile"]').trigger('click')
    await wrapper.find('[data-testid="field-name"]').setValue('新鉴权配置')
    expect(wrapper.text()).toContain('Token')
    expect(wrapper.find('[data-testid="field-secret"]').attributes('placeholder')).toBe(
      '粘贴 Bearer token',
    )

    await wrapper.find('[data-testid="field-auth-kind"]').setValue('api_key')
    expect(wrapper.text()).toContain('API Key')
    expect(wrapper.find('[data-testid="field-secret"]').attributes('placeholder')).toBe(
      '粘贴 API Key',
    )

    await wrapper.find('[data-testid="field-secret"]').setValue('sk-live')
    await wrapper.find('[data-testid="field-auth-kind"]').setValue('none')
    expect(wrapper.find('[data-testid="field-secret"]').exists()).toBe(false)

    await wrapper.find('[data-testid="profile-editor"]').trigger('submit')
    await flushPromises()

    const post = calls.find((call) => call.method === 'POST')
    expect(post?.body?.auth_kind).toBe('none')
    expect(Object.prototype.hasOwnProperty.call(post?.body ?? {}, 'secret')).toBe(false)
  })

  it('shows the doctor result after testing one profile', async () => {
    const calls: RecordedCall[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const call = record(input, init)
        calls.push(call)
        if (call.path.endsWith('/test')) {
          return makeResponse(makeReport('pass', passChecks))
        }
        return makeResponse([makeProfile()])
      }),
    )

    const wrapper = mountView()
    await flushPromises()

    await wrapper.find('[data-testid="test-profile"]').trigger('click')
    await flushPromises()

    const testCall = calls.find((call) => call.path === '/api/profiles/p1/test')
    expect(testCall?.method).toBe('POST')
    expect(wrapper.text()).toContain('通过')
    expect(wrapper.text()).toContain('4 项探测通过')
    expect(wrapper.find('[data-testid="test-profile"]').text()).toBe('测试连接')
  })

  it('previews CC Switch candidates and imports only the selected ones', async () => {
    const calls: RecordedCall[] = []
    const preview: CcSwitchPreview = {
      db_path: '/home/dev/.cc-switch/cc-switch.db',
      warnings: [],
      candidates: [
        {
          source_id: 'cc-1',
          name: 'CC 主配置',
          base_url: 'https://relay.example.com',
          auth_kinds: ['auth_token'],
          model_map: {
            main: 'claude-sonnet-4-5',
            opus: null,
            sonnet: null,
            haiku: null,
            fable: null,
            small_fast: null,
            subagent: null,
          },
          effort: null,
          model_settings: {},
          extra_env: {},
          already_imported: false,
        },
        {
          source_id: 'cc-2',
          name: 'CC 备用',
          base_url: null,
          auth_kinds: ['api_key'],
          model_map: {
            main: null,
            opus: null,
            sonnet: null,
            haiku: null,
            fable: null,
            small_fast: null,
            subagent: null,
          },
          effort: null,
          model_settings: {},
          extra_env: {},
          already_imported: false,
        },
      ],
    }
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const call = record(input, init)
        calls.push(call)
        if (call.path === '/api/profiles/import/cc-switch/preview') {
          return makeResponse(preview)
        }
        if (call.path === '/api/profiles/import/cc-switch') {
          return makeResponse({ created: [makeProfile({ id: 'p3', name: 'CC 主配置' })], skipped: [], errors: [] })
        }
        return makeResponse([])
      }),
    )

    const wrapper = mountView()
    await flushPromises()

    await wrapper.find('[data-testid="open-import"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="import-panel"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('/home/dev/.cc-switch/cc-switch.db')
    const checkboxes = wrapper.findAll('[data-testid="import-panel"] input[type="checkbox"]')
    expect(checkboxes).toHaveLength(2)
    await checkboxes[0]!.setValue(true)

    await wrapper.find('[data-testid="import-selected"]').trigger('click')
    await flushPromises()

    const importCall = calls.find((call) => call.path === '/api/profiles/import/cc-switch')
    expect(importCall?.method).toBe('POST')
    expect(importCall?.body?.selections).toEqual([{ source_id: 'cc-1' }])
    expect(wrapper.find('[data-testid="import-panel"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('已导入 1 份')
  })

  it('edits a profile without resending the stored token', async () => {
    const calls: RecordedCall[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        calls.push(record(input, init))
        if (init?.method === 'PATCH') {
          return makeResponse(makeProfile({ name: '改名后的配置' }))
        }
        return makeResponse([makeProfile()])
      }),
    )

    const wrapper = mountView()
    await flushPromises()

    await wrapper.find('[data-testid="edit-profile"]').trigger('click')
    expect(wrapper.find('[data-testid="profile-editor"]').exists()).toBe(true)
    const secret = wrapper.find('[data-testid="field-secret"]')
    expect(secret.attributes('placeholder')).toContain('已保存')
    await wrapper.find('[data-testid="field-name"]').setValue('改名后的配置')
    await wrapper.find('[data-testid="profile-editor"]').trigger('submit')
    await flushPromises()

    const patch = calls.find((call) => call.method === 'PATCH')
    expect(patch?.path).toBe('/api/profiles/p1')
    expect(patch?.body?.name).toBe('改名后的配置')
    expect(patch?.body).not.toHaveProperty('secret')
    expect(patch?.body).not.toHaveProperty('clear_secret')
    expect(wrapper.text()).toContain('改名后的配置')
  })

  it('requires confirmation before deleting a profile', async () => {
    const calls: RecordedCall[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const call = record(input, init)
        calls.push(call)
        if (call.method === 'DELETE') {
          return makeResponse({ id: 'p1', deleted: true })
        }
        return makeResponse([makeProfile()])
      }),
    )

    const wrapper = mountView()
    await flushPromises()

    await wrapper.find('[data-testid="delete-profile"]').trigger('click')
    expect(wrapper.text()).toContain('删除「主配置」？')

    await wrapper.find('[data-testid="cancel-delete"]').trigger('click')
    expect(calls.some((call) => call.method === 'DELETE')).toBe(false)

    await wrapper.find('[data-testid="delete-profile"]').trigger('click')
    await wrapper.find('[data-testid="confirm-delete"]').trigger('click')
    await flushPromises()

    expect(calls.some((call) => call.method === 'DELETE' && call.path === '/api/profiles/p1')).toBe(true)
  })
})
