import type {
  ChatEvent,
  SessionStartedEvent,
  TurnEndEvent,
} from '../api/chat'
import type { HistoryDetail, HistoryMessage } from '../api/history'

export type TurnReason = 'completed' | 'interrupted' | 'failed'

export interface ChatMessage {
  kind: 'message'
  id: string
  role: 'user' | 'assistant'
  text: string
}

export interface ToolCall {
  id: string
  toolUseId: string
  name: string
  input: Record<string, unknown>
  result: string | null
  isError: boolean
  running: boolean
}

export interface ThinkingItem {
  kind: 'thinking'
  id: string
  text: string
}

export interface ToolItem {
  kind: 'tool'
  id: string
  call: ToolCall
}

export type TranscriptItem = ChatMessage | ThinkingItem | ToolItem

export type BlockKind = 'text' | 'thinking'

/** Open content block that the next delta keeps appending to. */
export interface ChatBlock {
  kind: BlockKind
  id: string
}

export interface ChatUsage {
  totalCostUsd: number | null
  inputTokens: number | null
  outputTokens: number | null
}

export interface ChatTranscript {
  sessionId: string | null
  cwd: string | null
  model: string | null
  items: TranscriptItem[]
  usage: ChatUsage
  lastTurn: TurnReason | null
  lastError: string | null
  lastErrorCode: string | null
  closed: string | null
  block: ChatBlock | null
  seq: number
}

let nextId = 0

function newId(prefix: string): string {
  nextId += 1
  return prefix + '-' + String(nextId)
}

export function createTranscript(): ChatTranscript {
  return {
    sessionId: null,
    cwd: null,
    model: null,
    items: [],
    usage: { totalCostUsd: null, inputTokens: null, outputTokens: null },
    lastTurn: null,
    lastError: null,
    lastErrorCode: null,
    closed: null,
    block: null,
    seq: 0,
  }
}

export function withUserMessage(state: ChatTranscript, text: string): ChatTranscript {
  const message: ChatMessage = {
    kind: 'message',
    id: newId('user'),
    role: 'user',
    text,
  }
  return {
    ...state,
    items: [...state.items, message],
    block: null,
    lastTurn: null,
    lastError: null,
    lastErrorCode: null,
  }
}

export function beginTurn(state: ChatTranscript): ChatTranscript {
  return {
    ...state,
    block: null,
    lastTurn: null,
    lastError: null,
    lastErrorCode: null,
  }
}

export function failChatTurn(state: ChatTranscript): ChatTranscript {
  const items = state.items.map((item) =>
    item.kind === 'tool' && item.call.running
      ? { ...item, call: { ...item.call, running: false } }
      : item,
  )
  return { ...state, items, lastTurn: 'failed', block: null }
}

function numberValue(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) ? value : null
}

function textPart(part: unknown): string {
  if (typeof part === 'string') {
    return part
  }
  if (typeof part === 'object' && part !== null) {
    const text = (part as { text?: unknown }).text
    if (typeof text === 'string') {
      return text
    }
  }
  try {
    return JSON.stringify(part)
  } catch {
    return String(part)
  }
}

export function toolResultText(
  content: string | Array<Record<string, unknown>> | null,
): string {
  if (content === null) {
    return ''
  }
  if (typeof content === 'string') {
    return content
  }
  return content.map(textPart).join('\n')
}

function updateTool(
  items: TranscriptItem[],
  toolUseId: string,
  update: (call: ToolCall) => ToolCall,
): TranscriptItem[] {
  let updated = false
  const result = items.map((item) => {
    if (updated || item.kind !== 'tool' || item.call.toolUseId !== toolUseId) {
      return item
    }
    updated = true
    return { ...item, call: update(item.call) }
  })
  return result
}

function addTool(
  state: ChatTranscript,
  toolUseId: string,
  name: string,
  input: Record<string, unknown>,
  result: string | null,
  isError: boolean,
): ChatTranscript {
  const call: ToolCall = {
    id: newId('tool'),
    toolUseId,
    name,
    input,
    result,
    isError,
    running: result === null && !isError,
  }
  const item: ToolItem = { kind: 'tool', id: call.id, call }
  return { ...state, items: [...state.items, item] }
}

function appendTextBlock(
  state: ChatTranscript,
  kind: BlockKind,
  text: string,
  seq: number,
): ChatTranscript {
  const block = state.block
  if (block !== null && block.kind === kind) {
    const items = state.items.map((item) => {
      if (item.id !== block.id) {
        return item
      }
      if (item.kind === 'message' || item.kind === 'thinking') {
        return { ...item, text: item.text + text }
      }
      return item
    })
    return { ...state, items, seq }
  }
  if (kind === 'thinking') {
    const thinking: ThinkingItem = { kind: 'thinking', id: newId('thinking'), text }
    return {
      ...state,
      items: [...state.items, thinking],
      block: { kind, id: thinking.id },
      seq,
    }
  }
  const message: ChatMessage = {
    kind: 'message',
    id: newId('assistant'),
    role: 'assistant',
    text,
  }
  return {
    ...state,
    items: [...state.items, message],
    block: { kind, id: message.id },
    seq,
  }
}

export function applyChatEvent(state: ChatTranscript, event: ChatEvent): ChatTranscript {
  switch (event.type) {
    case 'session_started': {
      // `session_id` is the Claude CLI resume id; the Patchbay chat session id is
      // established when the session is opened and must stay authoritative.
      const started: SessionStartedEvent = event
      return {
        ...state,
        model: started.model,
        cwd: started.cwd,
        seq: event.seq,
      }
    }
    case 'assistant_delta':
      return appendTextBlock(state, 'text', event.text, event.seq)
    case 'thinking_delta':
      return appendTextBlock(state, 'thinking', event.text, event.seq)
    case 'tool_use': {
      const withTool = addTool(state, event.tool_use_id, event.name, event.input, null, false)
      return { ...withTool, block: null, seq: event.seq }
    }
    case 'tool_result': {
      const content = toolResultText(event.content)
      const hasTool = state.items.some(
        (item) => item.kind === 'tool' && item.call.toolUseId === event.tool_use_id,
      )
      const source = hasTool
        ? state
        : addTool(state, event.tool_use_id, 'tool', {}, null, event.is_error)
      const items = updateTool(source.items, event.tool_use_id, (call) => ({
        ...call,
        result: content,
        isError: event.is_error,
        running: false,
      }))
      return { ...source, items, block: null, seq: event.seq }
    }
    case 'result': {
      const totalCostUsd =
        numberValue(event.total_cost_usd) ?? state.usage.totalCostUsd
      return {
        ...state,
        usage: {
          totalCostUsd,
          inputTokens: numberValue(event.usage.input_tokens) ?? state.usage.inputTokens,
          outputTokens: numberValue(event.usage.output_tokens) ?? state.usage.outputTokens,
        },
        seq: event.seq,
      }
    }
    case 'error':
      return {
        ...state,
        lastError: event.message,
        lastErrorCode: event.code,
        seq: event.seq,
      }
    case 'closed':
      return {
        ...state,
        closed: event.reason,
        lastError: '会话已关闭，请新建对话。',
        lastErrorCode: 'chat_closed',
        seq: event.seq,
      }
    case 'turn_end': {
      const end: TurnEndEvent = event
      const items = state.items.map((item) =>
        item.kind === 'tool' && item.call.running
          ? { ...item, call: { ...item.call, running: false } }
          : item,
      )
      return {
        ...state,
        items,
        lastTurn: end.reason,
        block: null,
        seq: event.seq,
      }
    }
    default:
      return state
  }
}

export function transcriptItemsFromHistory(messages: HistoryMessage[]): TranscriptItem[] {
  return messages.map((message) => {
    if (message.kind === 'tool') {
      const toolUseId = message.tool_use_id ?? newId('history-tool')
      const call: ToolCall = {
        id: newId('tool'),
        toolUseId,
        name: message.tool_name ?? 'tool',
        input: message.tool_input ?? {},
        result: message.tool_result,
        isError: message.tool_is_error,
        running: false,
      }
      return { kind: 'tool', id: call.id, call }
    }
    return {
      kind: 'message',
      id: newId('history'),
      role: message.kind,
      text: message.text ?? '',
    }
  })
}

export function transcriptFromHistory(detail: HistoryDetail): ChatTranscript {
  return {
    ...createTranscript(),
    cwd: detail.cwd,
    model: detail.profile.model,
    items: transcriptItemsFromHistory(detail.messages),
    usage: {
      totalCostUsd: detail.total_cost_usd,
      inputTokens: null,
      outputTokens: null,
    },
  }
}

export function hasAssistantText(state: ChatTranscript): boolean {
  return state.items.some(
    (item) => item.kind === 'message' && item.role === 'assistant' && item.text.trim().length > 0,
  )
}

export function hasToolItems(state: ChatTranscript): boolean {
  return state.items.some((item) => item.kind === 'tool')
}
