import { ApiError, requestJson } from './client'
import { getLocalToken } from './profiles'

export type EnvScopeName = 'user' | 'machine'

export interface PathEntry {
  raw: string
  expanded: string
}

export interface EnvVariable {
  name: string
  value: string
  is_secret: boolean
  entries: PathEntry[]
}

export interface EnvScope {
  scope: EnvScopeName
  variables: EnvVariable[]
  warnings: string[]
}

export interface EnvSnapshot {
  supported: boolean
  platform: string
  scopes: EnvScope[]
  generated_at: string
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

export function fetchEnvSnapshot(): Promise<EnvSnapshot> {
  return call<EnvSnapshot>('/api/env', { headers: authHeaders(false) })
}

export function fetchEnvExport(): Promise<EnvExport> {
  return call<EnvExport>('/api/env/export', { headers: authHeaders(false) })
}

export function revealEnvVariable(
  scope: EnvScopeName,
  name: string,
): Promise<RevealedEnvVariable> {
  const query = new URLSearchParams({ scope, name })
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
