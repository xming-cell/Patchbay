import { ApiError, requestJson } from './client'
import { getLocalToken } from './profiles'

export type ToolConfigSourceKind = 'machine' | 'project' | 'ccswitch'
export type ToolConfigSourceState = 'parsed' | 'missing' | 'error'
export type ToolConfigCwdSource = 'current' | 'recent' | 'none'

export interface ToolConfigSource {
  id: string
  kind: ToolConfigSourceKind
  file_name: string
  path: string
  display_path: string
  state: ToolConfigSourceState
  readonly: boolean
  fields_count: number | null
  content: unknown
  raw_content: unknown
  masked: boolean
  truncated: boolean
  size_bytes: number | null
  error: string | null
  note: string | null
}

export interface ToolConfigTool {
  id: string
  name: string
  sources: ToolConfigSource[]
}

export interface ToolConfigSnapshot {
  generated_at: string
  cwd: string | null
  cwd_source: ToolConfigCwdSource
  tools: ToolConfigTool[]
}

export async function fetchToolConfig(): Promise<ToolConfigSnapshot> {
  const headers: Record<string, string> = {}
  const token = getLocalToken()
  if (token) {
    headers.Authorization = 'Bearer ' + token
  }
  try {
    return await requestJson<ToolConfigSnapshot>('/api/tool-config', { headers })
  } catch (error) {
    if (error instanceof ApiError) {
      throw error
    }
    const message = error instanceof Error ? error.message : '网络请求失败'
    throw new ApiError('network_error', message, 0)
  }
}
