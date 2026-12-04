import { ApiError, requestJson } from './client'

export type AuthKind = 'api_key' | 'auth_token' | 'none'
export type EffortLevel = 'low' | 'medium' | 'high' | 'xhigh' | 'max'
export type ProfileSource = 'manual' | 'native' | 'ccswitch'
export type DoctorStatus = 'pass' | 'fail'

export interface ModelMap {
  main: string | null
  opus: string | null
  sonnet: string | null
  haiku: string | null
  fable: string | null
  small_fast: string | null
  subagent: string | null
}

export interface Profile {
  id: string
  tool_id: string
  name: string
  base_url: string | null
  auth_kind: AuthKind
  model_map: ModelMap
  effort: EffortLevel | null
  model_settings: Record<string, Record<string, string>>
  extra_env: Record<string, string>
  source: ProfileSource
  source_id: string | null
  is_default: boolean
  created_at: string
  updated_at: string
  has_secret: boolean
}

export interface ProfileCreatePayload {
  name: string
  base_url?: string | null
  auth_kind?: AuthKind
  secret?: string | null
  model_map?: Partial<ModelMap>
  effort?: EffortLevel | null
  model_settings?: Record<string, Record<string, string>>
  extra_env?: Record<string, string>
  is_default?: boolean
}

export interface ProfileUpdatePayload {
  name?: string
  base_url?: string | null
  auth_kind?: AuthKind
  secret?: string | null
  clear_secret?: boolean
  model_map?: Partial<ModelMap>
  effort?: EffortLevel | null
  model_settings?: Record<string, Record<string, string>>
  extra_env?: Record<string, string>
  is_default?: boolean
}

export interface DeleteProfileResult {
  id: string
  deleted: boolean
}

export interface ErrorInfo {
  code: string
  message: string
}

export interface DoctorCheck {
  name: string
  status: DoctorStatus
  detail: string | null
  latency_ms: number
}

export interface DoctorReport {
  profile_id: string
  checks: DoctorCheck[]
  overall: DoctorStatus
  error: ErrorInfo | null
  started_at: string
  finished_at: string
  model_requests: number
}

export interface CcSwitchCandidate {
  source_id: string
  name: string
  base_url: string | null
  auth_kinds: AuthKind[]
  model_map: ModelMap
  effort: EffortLevel | null
  model_settings: Record<string, Record<string, string>>
  extra_env: Record<string, string>
  already_imported: boolean
}

export interface CcSwitchPreview {
  db_path: string
  candidates: CcSwitchCandidate[]
  warnings: string[]
}

export interface CcSwitchImportSelection {
  source_id: string
  auth_kind?: AuthKind
  name?: string
}

export interface CcSwitchImportResult {
  created: Profile[]
  skipped: string[]
  errors: ErrorInfo[]
}

export interface DoctorProbeInfo {
  name: string
  label: string
  description: string
  requires_credentials: boolean
}

export interface DoctorProbesResponse {
  probes: DoctorProbeInfo[]
  sdk_available: boolean
  sdk_version: string | null
}

let localToken: string | null = null
const tokenListeners = new Set<() => void>()

/** Keep the local API bearer token in memory only (ADR-021: no localStorage). */
export function setLocalToken(token: string | null): void {
  const trimmed = token?.trim() ?? ''
  const next = trimmed ? trimmed : null
  if (localToken === next) {
    return
  }
  localToken = next
  for (const listener of tokenListeners) {
    listener()
  }
}

/** Notify callers when the in-memory token changes; returns an unsubscribe function. */
export function onLocalTokenChange(listener: () => void): () => void {
  tokenListeners.add(listener)
  return () => {
    tokenListeners.delete(listener)
  }
}

/** The token comes from ?token= / #token= on the self-test page or from setLocalToken. */
export function getLocalToken(): string | null {
  return localToken ?? tokenFromLocation()
}

function tokenFromLocation(): string | null {
  if (typeof window === 'undefined') {
    return null
  }
  const query = new URLSearchParams(window.location.search).get('token')
  if (query) {
    return query.trim()
  }
  const hash = window.location.hash.replace(/^#/, '')
  const fromHash = new URLSearchParams(hash).get('token')
  return fromHash?.trim() ?? null
}

export function authHeaders(hasBody: boolean): Record<string, string> {
  const headers: Record<string, string> = {}
  if (hasBody) {
    headers['Content-Type'] = 'application/json'
  }
  const token = getLocalToken()
  if (token) {
    headers.Authorization = 'Bearer ' + token
  }
  return headers
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  try {
    return await requestJson<T>(path, init)
  } catch (error) {
    if (error instanceof ApiError) {
      throw error
    }
    const message = error instanceof Error ? error.message : '网络请求失败'
    throw new ApiError('network_error', message, 0)
  }
}

export function listProfiles(): Promise<Profile[]> {
  return call<Profile[]>('/api/profiles', { headers: authHeaders(false) })
}

export function createProfile(payload: ProfileCreatePayload): Promise<Profile> {
  return call<Profile>('/api/profiles', {
    method: 'POST',
    headers: authHeaders(true),
    body: JSON.stringify(payload),
  })
}

export function updateProfile(id: string, payload: ProfileUpdatePayload): Promise<Profile> {
  return call<Profile>('/api/profiles/' + encodeURIComponent(id), {
    method: 'PATCH',
    headers: authHeaders(true),
    body: JSON.stringify(payload),
  })
}

export function deleteProfile(id: string): Promise<DeleteProfileResult> {
  return call<DeleteProfileResult>('/api/profiles/' + encodeURIComponent(id), {
    method: 'DELETE',
    headers: authHeaders(false),
  })
}

export function previewCcSwitchImport(): Promise<CcSwitchPreview> {
  return call<CcSwitchPreview>('/api/profiles/import/cc-switch/preview', {
    method: 'POST',
    headers: authHeaders(false),
  })
}

export function importCcSwitch(
  selections: CcSwitchImportSelection[],
): Promise<CcSwitchImportResult> {
  return call<CcSwitchImportResult>('/api/profiles/import/cc-switch', {
    method: 'POST',
    headers: authHeaders(true),
    body: JSON.stringify({ selections }),
  })
}

export function runDoctor(profileId: string): Promise<DoctorReport> {
  return call<DoctorReport>('/api/profiles/' + encodeURIComponent(profileId) + '/test', {
    method: 'POST',
    headers: authHeaders(false),
  })
}

export function fetchDoctorProbes(): Promise<DoctorProbesResponse> {
  return call<DoctorProbesResponse>('/api/doctor/probes', { headers: authHeaders(false) })
}
