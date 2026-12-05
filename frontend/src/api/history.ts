import { ApiError, requestJson } from './client'
import { authHeaders, type EffortLevel } from './profiles'

export type HistoryStatus = 'active' | 'closed' | 'interrupted'
export type HistoryMessageKind = 'user' | 'assistant' | 'tool'

export interface HistoryProfileSnapshot {
  name: string
  base_url: string | null
  model: string | null
  effort: EffortLevel | null
}

export interface HistoryMessage {
  kind: HistoryMessageKind
  text: string | null
  tool_name: string | null
  tool_input: Record<string, unknown> | null
  tool_result: string | null
  tool_is_error: boolean
  tool_use_id: string | null
}

export interface HistorySummary {
  id: string
  title: string
  created_at: string
  updated_at: string
  tool_id: string
  profile_id: string
  profile: HistoryProfileSnapshot
  cwd: string
  status: HistoryStatus
  archived: boolean
  cli_version: string
  total_cost_usd: number
  message_count: number
  resumable: boolean
}

export interface HistoryDetail extends HistorySummary {
  cli_session_id: string | null
  messages: HistoryMessage[]
  turn_count: number
}

export interface HistoryListResponse {
  items: HistorySummary[]
  total: number
  limit: number
  offset: number
}

export interface HistoryArchiveResponse {
  id: string
  archived: boolean
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  try {
    return await requestJson<T>(path, init)
  } catch (error) {
    if (error instanceof ApiError) {
      throw error
    }
    const message = error instanceof Error ? error.message : '无法连接本地服务'
    throw new ApiError('network_error', message, 0)
  }
}

export interface ListHistoryOptions {
  archived?: boolean
  limit?: number
  offset?: number
}

export function listHistory(options: ListHistoryOptions = {}): Promise<HistoryListResponse> {
  const archived = options.archived ?? false
  const limit = options.limit ?? 50
  const offset = options.offset ?? 0
  const query = new URLSearchParams({
    archived: String(archived),
    limit: String(limit),
    offset: String(offset),
  })
  return call<HistoryListResponse>('/api/history?' + query.toString(), {
    headers: authHeaders(false),
  })
}

export function getHistory(id: string): Promise<HistoryDetail> {
  return call<HistoryDetail>('/api/history/' + encodeURIComponent(id), {
    headers: authHeaders(false),
  })
}

export function archiveHistory(id: string): Promise<HistoryArchiveResponse> {
  return call<HistoryArchiveResponse>(
    '/api/history/' + encodeURIComponent(id) + '/archive',
    { method: 'POST', headers: authHeaders(false) },
  )
}

export function unarchiveHistory(id: string): Promise<HistoryArchiveResponse> {
  return call<HistoryArchiveResponse>(
    '/api/history/' + encodeURIComponent(id) + '/unarchive',
    { method: 'POST', headers: authHeaders(false) },
  )
}
