import { ApiError } from './client'
import type { HistoryProfileSnapshot } from './history'
import { authHeaders, type EffortLevel } from './profiles'

export interface OpenChatSessionPayload {
  profile_id?: string | null
  cwd?: string | null
  history_id?: string | null
  model?: string | null
  effort?: EffortLevel | null
}

export interface ChatSessionInfo {
  session_id: string
  profile_id: string
  cwd: string
  state: 'open' | 'idle' | 'closed'
  cli_session_id: string | null
  total_cost_usd: number
  model: string | null
  effort: EffortLevel | null
  history_id: string | null
  resumed: boolean
  profile_name: string | null
  profile_snapshot: HistoryProfileSnapshot | null
}

interface BaseEvent {
  seq: number
}

export interface SessionStartedEvent extends BaseEvent {
  type: 'session_started'
  session_id: string
  model: string | null
  cwd: string
  tools: string[]
  permission_mode: string | null
}

export interface AssistantDeltaEvent extends BaseEvent {
  type: 'assistant_delta'
  text: string
}

export interface ThinkingDeltaEvent extends BaseEvent {
  type: 'thinking_delta'
  text: string
}

export interface ToolUseEvent extends BaseEvent {
  type: 'tool_use'
  tool_use_id: string
  name: string
  input: Record<string, unknown>
}

export interface ToolResultEvent extends BaseEvent {
  type: 'tool_result'
  tool_use_id: string
  content: string | Array<Record<string, unknown>> | null
  is_error: boolean
}

export interface ResultEvent extends BaseEvent {
  type: 'result'
  subtype: string
  is_error: boolean
  num_turns: number
  duration_ms: number
  total_cost_usd: number | null
  usage: Record<string, unknown>
  result_text: string | null
  session_id: string | null
}

export interface ChatErrorEvent extends BaseEvent {
  type: 'error'
  code: string
  message: string
}

export interface SessionClosedEvent extends BaseEvent {
  type: 'closed'
  reason: string
}

export interface TurnEndEvent extends BaseEvent {
  type: 'turn_end'
  reason: 'completed' | 'interrupted' | 'failed'
}

export type ChatEvent =
  | SessionStartedEvent
  | AssistantDeltaEvent
  | ThinkingDeltaEvent
  | ToolUseEvent
  | ToolResultEvent
  | ResultEvent
  | ChatErrorEvent
  | SessionClosedEvent
  | TurnEndEvent

async function responseError(response: Response): Promise<ApiError> {
  let code = 'http_error'
  let message = '请求失败：' + String(response.status)
  try {
    const body = (await response.json()) as { code?: unknown; message?: unknown }
    if (typeof body.code === 'string') {
      code = body.code
    }
    if (typeof body.message === 'string') {
      message = body.message
    }
  } catch {
    // Non-JSON error body: keep the status-based message.
  }
  return new ApiError(code, message, response.status)
}

export async function openChatSession(
  payload: OpenChatSessionPayload,
): Promise<ChatSessionInfo> {
  let response: Response
  try {
    response = await fetch('/api/chat/sessions', {
      method: 'POST',
      headers: authHeaders(true),
      body: JSON.stringify(payload),
    })
  } catch (reason) {
    throw new ApiError(
      'network_error',
      reason instanceof Error ? reason.message : '无法连接本地服务',
      0,
    )
  }
  if (!response.ok) {
    throw await responseError(response)
  }
  return (await response.json()) as ChatSessionInfo
}

export async function getChatSession(sessionId: string): Promise<ChatSessionInfo | null> {
  let response: Response
  try {
    response = await fetch('/api/chat/sessions/' + encodeURIComponent(sessionId), {
      method: 'GET',
      headers: authHeaders(false),
    })
  } catch (reason) {
    throw new ApiError(
      'network_error',
      reason instanceof Error ? reason.message : '无法连接本地服务',
      0,
    )
  }
  if (response.status === 404) {
    return null
  }
  if (!response.ok) {
    throw await responseError(response)
  }
  return (await response.json()) as ChatSessionInfo
}

export async function interruptChatSession(sessionId: string): Promise<boolean> {
  let response: Response
  try {
    response = await fetch(
      '/api/chat/sessions/' + encodeURIComponent(sessionId) + '/interrupt',
      { method: 'POST', headers: authHeaders(false) },
    )
  } catch (reason) {
    throw new ApiError(
      'network_error',
      reason instanceof Error ? reason.message : '无法连接本地服务',
      0,
    )
  }
  if (!response.ok) {
    throw await responseError(response)
  }
  const body = (await response.json()) as { interrupted?: boolean }
  return body.interrupted === true
}

export async function closeChatSession(sessionId: string): Promise<void> {
  let response: Response
  try {
    response = await fetch('/api/chat/sessions/' + encodeURIComponent(sessionId), {
      method: 'DELETE',
      headers: authHeaders(false),
    })
  } catch (reason) {
    throw new ApiError(
      'network_error',
      reason instanceof Error ? reason.message : '无法连接本地服务',
      0,
    )
  }
  if (!response.ok && response.status !== 404) {
    throw await responseError(response)
  }
}

function parseFrame(frame: string): ChatEvent[] {
  const data: string[] = []
  for (const line of frame.split('\n')) {
    if (line.startsWith('data:')) {
      data.push(line.slice(5).replace(/^ /, ''))
    }
  }
  if (data.length === 0) {
    return []
  }
  try {
    const parsed: unknown = JSON.parse(data.join('\n'))
    if (
      typeof parsed === 'object' &&
      parsed !== null &&
      typeof (parsed as { type?: unknown }).type === 'string'
    ) {
      return [parsed as ChatEvent]
    }
  } catch {
    // A malformed frame is skipped; the rest of the stream stays usable.
  }
  return []
}

export async function* streamTurn(
  sessionId: string,
  text: string,
  signal?: AbortSignal,
): AsyncGenerator<ChatEvent> {
  let response: Response
  try {
    response = await fetch(
      '/api/chat/sessions/' + encodeURIComponent(sessionId) + '/turns',
      {
        method: 'POST',
        headers: authHeaders(true),
        body: JSON.stringify({ text }),
        signal,
      },
    )
  } catch (reason) {
    throw new ApiError(
      'network_error',
      reason instanceof Error ? reason.message : '无法连接本地服务',
      0,
    )
  }
  if (!response.ok) {
    throw await responseError(response)
  }
  if (!response.body) {
    throw new ApiError('network_error', '响应没有可读流', 0)
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let ended = false
  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) {
        ended = true
        break
      }
      buffer += decoder.decode(value, { stream: true })
      buffer = buffer.replace(/\r\n/g, '\n')
      let boundary = buffer.indexOf('\n\n')
      while (boundary >= 0) {
        const frame = buffer.slice(0, boundary)
        buffer = buffer.slice(boundary + 2)
        for (const event of parseFrame(frame)) {
          yield event
        }
        boundary = buffer.indexOf('\n\n')
      }
    }
    buffer += decoder.decode()
    buffer = buffer.replace(/\r\n/g, '\n')
    if (buffer.trim().length > 0) {
      for (const event of parseFrame(buffer)) {
        yield event
      }
    }
  } finally {
    if (!ended) {
      try {
        await reader.cancel()
      } catch {
        // The body may already be aborted; releasing the lock is enough.
      }
    }
    reader.releaseLock()
  }
}
