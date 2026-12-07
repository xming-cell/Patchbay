import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia } from 'pinia'
import { flushPromises, mount } from '@vue/test-utils'

import OnboardingWizard from '../components/onboarding/OnboardingWizard.vue'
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
    profile_id: 'p9',
    checks,
    overall,
    error: null,
    started_at: '2026-01-01T00:00:00Z',
    finished_at: '2026-01-01T00:00:01Z',
    model_requests: 2,
  }
}

function makePreview(candidates: CcSwitchPreview['candidates']): CcSwitchPreview {
  return {
    db_path: '/home/dev/.cc-switch/cc-switch.db',
    warnings: [],
    candidates,
  }
}

function mountWizard() {
  return mount(OnboardingWizard, { global: { plugins: [createPinia()] } })
}

describe('OnboardingWizard', () => {
  beforeEach(() => {
    setLocalToken('test-token')
  })

  afterEach(() => {
    setLocalToken(null)
    vi.unstubAllGlobals()
  })

  it('creates a default profile from the manual form and refuses invalid input', async () => {
    const calls: RecordedCall[] = []
    const created = makeProfile({ id: 'p9', name: '新配置', has_secret: true, is_default: true })
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const call = record(input, init)
        calls.push(call)
        if (call.method === 'POST' && call.path === '/api/profiles') {
          return makeResponse(created)
        }
        return makeResponse([])
      }),
    )

    const wrapper = mountWizard()
    await wrapper.get('[data-testid="wizard-manual"]').trigger('click')
    await flushPromises()

    await wrapper.get('[data-testid="profile-editor"]').trigger('submit')
    await flushPromises()
    expect(wrapper.find('[data-testid="error-name"]').text()).toContain('名称不能为空')
    expect(calls).toHaveLength(0)

    await wrapper.get('[data-testid="field-name"]').setValue('新配置')
    await wrapper.get('[data-testid="field-base-url"]').setValue('not a url')
    await wrapper.get('[data-testid="profile-editor"]').trigger('submit')
    await flushPromises()
    expect(wrapper.find('[data-testid="error-base-url"]').text()).toContain('http(s)')
    expect(calls).toHaveLength(0)

    await wrapper.get('[data-testid="field-base-url"]').setValue('https://new.example.com/v1')
    await wrapper.get('[data-testid="field-secret"]').setValue('sk-live')
    await wrapper.get('[data-testid="profile-editor"]').trigger('submit')
    await flushPromises()

    const post = calls.find((call) => call.method === 'POST')
    expect(post?.path).toBe('/api/profiles')
    expect(post?.body?.name).toBe('新配置')
    expect(post?.body?.is_default).toBe(true)
    expect(post?.body?.secret).toBe('sk-live')
    expect(wrapper.find('[data-testid="wizard-test"]').exists()).toBe(true)
    expect(wrapper.text()).not.toContain('sk-live')
  })

  it('imports CC Switch candidates, makes one default and asks for the missing credential', async () => {
    const calls: RecordedCall[] = []
    const imported = makeProfile({
      id: 'p3',
      name: 'CC 主配置',
      is_default: false,
      has_secret: false,
      source: 'ccswitch',
      source_id: 'cc-1',
    })
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const call = record(input, init)
        calls.push(call)
        if (call.path === '/api/profiles/import/cc-switch/preview') {
          return makeResponse(
            makePreview([
              {
                source_id: 'cc-1',
                name: 'CC 主配置',
                base_url: 'https://relay.example.com',
                auth_kinds: ['auth_token'],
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
            ]),
          )
        }
        if (call.path === '/api/profiles/import/cc-switch') {
          return makeResponse({ created: [imported], skipped: [], errors: [] })
        }
        if (call.method === 'PATCH' && call.path === '/api/profiles/p3') {
          const withSecret = call.body?.secret !== undefined
          return makeResponse({ ...imported, is_default: true, has_secret: withSecret })
        }
        return makeResponse([])
      }),
    )

    const wrapper = mountWizard()
    await wrapper.get('[data-testid="wizard-import"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="wizard-import-panel"]').exists()).toBe(true)
    const boxes = wrapper.findAll('[data-testid="wizard-import-panel"] input[type="checkbox"]')
    expect(boxes).toHaveLength(1)
    await boxes[0]!.setValue(true)
    await wrapper.get('[data-testid="wizard-import-selected"]').trigger('click')
    await flushPromises()

    const importCall = calls.find((call) => call.path === '/api/profiles/import/cc-switch')
    expect(importCall?.body?.selections).toEqual([{ source_id: 'cc-1' }])
    const defaultCall = calls.find((call) => call.method === 'PATCH')
    expect(defaultCall?.body?.is_default).toBe(true)
    expect(wrapper.find('[data-testid="wizard-credential"]').exists()).toBe(true)

    await wrapper.get('[data-testid="field-secret"]').setValue('sk-cc')
    await wrapper.get('[data-testid="profile-editor"]').trigger('submit')
    await flushPromises()

    const patches = calls.filter((call) => call.method === 'PATCH')
    const secretCall = patches[patches.length - 1]
    expect(secretCall?.body?.secret).toBe('sk-cc')
    expect(wrapper.find('[data-testid="wizard-test"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('已保存')
  })

  it('shows doctor results without gating the finish action', async () => {
    const checks: DoctorCheck[] = [
      { name: 'dialogue', status: 'pass', detail: null, latency_ms: 120 },
      { name: 'protection', status: 'fail', detail: 'doctor_budget_exceeded', latency_ms: 0 },
    ]
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const call = record(input, init)
        if (call.path === '/api/profiles/p9/test') {
          return makeResponse(makeReport('fail', checks))
        }
        if (call.method === 'POST' && call.path === '/api/profiles') {
          return makeResponse(makeProfile({ id: 'p9', name: '新配置' }))
        }
        return makeResponse([])
      }),
    )

    const wrapper = mountWizard()
    await wrapper.get('[data-testid="wizard-manual"]').trigger('click')
    await wrapper.get('[data-testid="field-name"]').setValue('新配置')
    await wrapper.get('[data-testid="field-base-url"]').setValue('https://new.example.com/v1')
    await wrapper.get('[data-testid="field-secret"]').setValue('sk-live')
    await wrapper.get('[data-testid="profile-editor"]').trigger('submit')
    await flushPromises()

    expect(wrapper.find('[data-testid="wizard-test"]').exists()).toBe(true)
    expect(wrapper.get('[data-testid="wizard-finish"]').attributes('disabled')).toBeUndefined()

    await wrapper.get('[data-testid="wizard-run-test"]').trigger('click')
    await flushPromises()

    expect(wrapper.findAll('[data-testid="wizard-check"]')).toHaveLength(2)
    expect(wrapper.text()).toContain('dialogue')
    expect(wrapper.text()).toContain('120 ms')
    expect(wrapper.text()).toContain('protection')
    expect(wrapper.text()).toContain('doctor_budget_exceeded')
    expect(wrapper.text()).toContain('通过')
    expect(wrapper.text()).toContain('失败')

    await wrapper.get('[data-testid="wizard-finish"]').trigger('click')
    expect(wrapper.emitted('done')).toHaveLength(1)
  })

  it('keeps manual creation available when CC Switch has no candidates', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        if (String(input) === '/api/profiles/import/cc-switch/preview') {
          return makeResponse(makePreview([]))
        }
        return makeResponse([])
      }),
    )

    const wrapper = mountWizard()
    await wrapper.get('[data-testid="wizard-import"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="wizard-import-empty"]').exists()).toBe(true)
    await wrapper.get('[data-testid="wizard-manual-fallback"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="profile-editor"]').exists()).toBe(true)
  })

  it('emits skip from the header', async () => {
    const wrapper = mountWizard()
    await wrapper.get('[data-testid="wizard-skip"]').trigger('click')
    expect(wrapper.emitted('skip')).toHaveLength(1)
  })
})
