import { ApiError, requestJson } from './client'
import { getLocalToken } from './profiles'

export type EnvScopeName = 'user' | 'machine' | 'wsl'

export interface PathEntry {
  raw: string
  expanded: string
  duplicate: boolean
  exists: boolean | null
}

export interface EnvVariable {
  name: string
  value: string
  expanded_value: string
  is_secret: boolean
  registry_type: string | null
  entries: PathEntry[]
}

export interface EnvScope {
  scope: EnvScopeName
  variables: EnvVariable[]
  warnings: string[]
  source?: 'windows' | 'wsl'
  distro?: string
}

export interface EnvSnapshot {
  supported: boolean
  platform: string
  scopes: EnvScope[]
  generated_at: string
  warnings?: string[]
}

export interface EnvExport {
  supported: boolean
  exported_at: string
  values_revealed: boolean
  platform: string
  scopes: EnvScope[]
}

export interface RevealedEnvVariable {
  name: string
  value: string
}

export interface OpenEditorResult {
  opened: boolean
  fallback: boolean
  message: string
}

export interface OpenPathResult {
  opened: boolean
  message: string
}

function authHeaders(hasBody: boolean): Record<string, string> {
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

export function fetchEnvSnapshot(refresh = false): Promise<EnvSnapshot> {
  const query = refresh ? '?refresh=true' : ''
  return call<EnvSnapshot>('/api/env' + query, { headers: authHeaders(false) })
}

export function fetchEnvExport(): Promise<EnvExport> {
  return call<EnvExport>('/api/env/export', { headers: authHeaders(false) })
}

export function revealEnvVariable(
  scope: EnvScopeName,
  name: string,
  source: 'windows' | 'wsl' = 'windows',
  distro: string = '',
): Promise<RevealedEnvVariable> {
  const query = new URLSearchParams({ scope, name })
  if (source === 'wsl') {
    query.set('source', 'wsl')
    if (distro) {
      query.set('distro', distro)
    }
  }
  return call<RevealedEnvVariable>('/api/env/variable?' + query.toString(), {
    headers: authHeaders(false),
  })
}

export function openEnvEditor(): Promise<OpenEditorResult> {
  return call<OpenEditorResult>('/api/env/open-editor', {
    method: 'POST',
    headers: authHeaders(false),
  })
}

export function openEnvPath(
  path: string,
  source: 'windows' | 'wsl',
  distro: string = '',
): Promise<OpenPathResult> {
  return call<OpenPathResult>('/api/env/open-path', {
    method: 'POST',
    headers: authHeaders(true),
    body: JSON.stringify({ path, source, distro }),
  })
}
