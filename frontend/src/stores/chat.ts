import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import {
  closeChatSession,
  getChatSession,
  interruptChatSession,
  openChatSession,
  streamTurn,
  type ChatEvent,
  type ChatSessionInfo,
} from '../api/chat'
import { ApiError } from '../api/client'
import { getHistory, type HistoryDetail } from '../api/history'
import type { EffortLevel } from '../api/profiles'
import {
  applyChatEvent,
  beginTurn,
  createTranscript,
  hasAssistantText,
  hasToolItems,
  transcriptFromHistory,
  withUserMessage,
} from './chatEvents'

export type ChatPhase = 'idle' | 'opening' | 'streaming' | 'stopping'

export interface ChatSelection {
  profileId: string
  cwd: string
  model: string | null
  effort: EffortLevel | null
}

export interface ResumedConversation {
  historyId: string
  createdAt: string
  profileName: string | null
  model: string | null
  effort: EffortLevel | null
}

export interface ResumeOutcome {
  ok: boolean
  message: string
  code: string
}

const CLOSED_CODES = new Set(['chat_closed', 'chat_session_not_found'])
const ACTIVE_CHAT_KEY = 'patchbay.active-chat'

interface StoredActiveChat {
  sessionId: string
  historyId: string | null
}

function readActiveChat(): StoredActiveChat | null {
  if (typeof window === 'undefined') {
    return null
  }
  try {
    const raw = window.sessionStorage.getItem(ACTIVE_CHAT_KEY)
    if (!raw) {
      return null
    }
    const parsed: unknown = JSON.parse(raw)
    if (typeof parsed !== 'object' || parsed === null) {
      return null
    }
    const sessionId = (parsed as { sessionId?: unknown }).sessionId
    const historyId = (parsed as { historyId?: unknown }).historyId
    if (typeof sessionId !== 'string' || sessionId.length === 0) {
      return null
    }
    return {
      sessionId,
      historyId: typeof historyId === 'string' ? historyId : null,
    }
  } catch {
    return null
  }
}

function friendlyError(reason: unknown): { message: string; code: string; unauthorized: boolean } {
  const error =
    reason instanceof ApiError
      ? reason
      : new ApiError(
          'network_error',
          reason instanceof Error ? reason.message : '网络请求失败',
          0,
        )
  if (error.status === 401 || error.code === 'unauthorized') {
    return {
      message: '需要本地访问令牌：请在配置中粘贴，或用 ?token= 打开此页。',
      code: 'unauthorized',
      unauthorized: true,
    }
  }
  const messages: Record<string, string> = {
    chat_busy: '当前会话仍在生成，请先停止或稍后重试。',
    chat_closed: '会话已关闭，请新建对话。',
    chat_session_not_found: '会话不存在或已关闭，请新建对话。',
    chat_capacity: '同时进行的对话过多，请关闭其他对话后重试。',
    chat_cwd_invalid: '工作目录无效，请重新选择。',
    chat_resume_failed: '无法恢复上一次会话，请新建对话后重试。',
    no_credentials: '该 Profile 没有可用凭据，请先在配置中填写。',
    chat_model_invalid: '所选模型不在该 Profile 的模型列表中，请重新选择。',
    network_error: '无法连接本地服务，请确认后端仍在运行。',
  }
  return {
    message: messages[error.code] ?? error.message,
    code: error.code,
    unauthorized: false,
  }
}

export const useChatStore = defineStore('chat', () => {
  const transcript = ref(createTranscript())
  const phase = ref<ChatPhase>('idle')
  const error = ref<string | null>(null)
  const errorCode = ref<string | null>(null)
  const unauthorized = ref(false)
  const lastUserText = ref<string | null>(null)
  const profileId = ref<string | null>(null)
  const model = ref<string | null>(null)
  const effort = ref<EffortLevel | null>(null)
  const historyId = ref<string | null>(null)
  const resumedFrom = ref<ResumedConversation | null>(null)
  let runCounter = 0
  let activeController: AbortController | null = null

  const busy = computed(() => phase.value !== 'idle')
  const opening = computed(() => phase.value === 'opening')
  const streaming = computed(
    () => phase.value === 'streaming' || phase.value === 'stopping',
  )
  const stopping = computed(() => phase.value === 'stopping')
  const locked = computed(
    () =>
      transcript.value.sessionId !== null ||
      transcript.value.items.some(
        (item) => item.kind === 'message' && item.role === 'user',
      ),
  )
  const canRetry = computed(
    () =>
      !busy.value &&
      transcript.value.lastTurn === 'failed' &&
      !hasAssistantText(transcript.value) &&
      !hasToolItems(transcript.value) &&
      transcript.value.closed === null &&
      lastUserText.value !== null &&
      !CLOSED_CODES.has(errorCode.value ?? ''),
  )
  const retryNeedsNewConversation = computed(
    () =>
      transcript.value.closed !== null ||
      CLOSED_CODES.has(errorCode.value ?? ''),
  )
  const hasMessages = computed(() => transcript.value.items.length > 0)

  function configure(nextProfileId: string, nextModel: string | null, nextEffort: EffortLevel | null): void {
    if (locked.value) {
      return
    }
    profileId.value = nextProfileId
    model.value = nextModel
    effort.value = nextEffort
  }

  function selectModel(nextProfileId: string, nextModel: string | null): void {
    if (locked.value) {
      return
    }
    profileId.value = nextProfileId
    model.value = nextModel
  }

  function selectEffort(nextEffort: EffortLevel | null): void {
    if (locked.value) {
      return
    }
    effort.value = nextEffort
  }

  function rememberActiveChat(): void {
    const sessionId = transcript.value.sessionId
    if (typeof window === 'undefined' || sessionId === null) {
      return
    }
    try {
      const stored: StoredActiveChat = { sessionId, historyId: historyId.value }
      window.sessionStorage.setItem(ACTIVE_CHAT_KEY, JSON.stringify(stored))
    } catch {
      // A blocked storage backend only loses refresh recovery.
    }
  }

  function forgetActiveChat(): void {
    if (typeof window === 'undefined') {
      return
    }
    try {
      window.sessionStorage.removeItem(ACTIVE_CHAT_KEY)
    } catch {
      // Nothing useful to do when storage is unavailable.
    }
  }

  function applySessionInfo(info: ChatSessionInfo, createdAt: string | null): void {
    transcript.value = {
      ...transcript.value,
      sessionId: info.session_id,
      model: info.model,
      cwd: info.cwd,
    }
    historyId.value = info.history_id
    if (info.resumed && info.history_id !== null && info.profile_snapshot !== null && createdAt !== null) {
      resumedFrom.value = {
        historyId: info.history_id,
        createdAt,
        profileName: info.profile_name ?? info.profile_snapshot.name,
        model: info.profile_snapshot.model,
        effort: info.profile_snapshot.effort,
      }
    } else {
      resumedFrom.value = null
    }
    rememberActiveChat()
  }

  function resetError(): void {
    error.value = null
    errorCode.value = null
    unauthorized.value = false
  }

  function failureOutcome(reason: unknown): ResumeOutcome {
    const friendly = friendlyError(reason)
    return { ok: false, message: friendly.message, code: friendly.code }
  }

  function applyFailure(reason: unknown): void {
    const friendly = friendlyError(reason)
    error.value = friendly.message
    errorCode.value = friendly.code
    unauthorized.value = friendly.unauthorized
  }

  function applyEvent(event: ChatEvent): void {
    transcript.value = applyChatEvent(transcript.value, event)
    if (event.type === 'error') {
      error.value = event.message
      errorCode.value = event.code
    }
  }

  async function ensureSession(selection: ChatSelection): Promise<boolean> {
    if (transcript.value.sessionId !== null) {
      return true
    }
    phase.value = 'opening'
    resetError()
    try {
      const info = await openChatSession({
        profile_id: selection.profileId,
        cwd: selection.cwd,
        model: selection.model,
        effort: selection.effort,
      })
      applySessionInfo(info, null)
      return true
    } catch (reason) {
      applyFailure(reason)
      return false
    } finally {
      if (phase.value === 'opening') {
        phase.value = 'idle'
      }
    }
  }

  async function runTurn(text: string): Promise<void> {
    const sessionId = transcript.value.sessionId
    if (sessionId === null) {
      error.value = '会话不存在或已关闭，请新建对话。'
      errorCode.value = 'chat_session_not_found'
      return
    }
    const runId = ++runCounter
    const controller = new AbortController()
    activeController = controller
    transcript.value = beginTurn(transcript.value)
    phase.value = 'streaming'
    resetError()
    let sawEnd = false
    try {
      for await (const event of streamTurn(sessionId, text, controller.signal)) {
        if (runId !== runCounter) {
          return
        }
        if (sawEnd) {
          continue
        }
        applyEvent(event)
        if (event.type === 'turn_end') {
          sawEnd = true
        }
      }
      if (runId !== runCounter) {
        return
      }
      if (!sawEnd) {
        error.value = '连接中断，可重试。'
        errorCode.value = 'stream_interrupted'
        transcript.value = {
          ...transcript.value,
          lastTurn: 'failed',
        }
      }
    } catch (reason) {
      if (runId !== runCounter) {
        return
      }
      applyFailure(reason)
      if (!sawEnd) {
        transcript.value = {
          ...transcript.value,
          lastTurn: 'failed',
        }
      }
    } finally {
      if (activeController === controller) {
        activeController = null
      }
      if (runId === runCounter) {
        phase.value = 'idle'
      }
    }
  }

  async function send(text: string, selection: ChatSelection): Promise<boolean> {
    const trimmed = text.trim()
    if (!trimmed || busy.value) {
      return false
    }
    if (!(await ensureSession(selection))) {
      return false
    }
    lastUserText.value = trimmed
    transcript.value = withUserMessage(transcript.value, trimmed)
    await runTurn(trimmed)
    return true
  }

  async function retry(): Promise<boolean> {
    if (!canRetry.value || lastUserText.value === null) {
      return false
    }
    if (transcript.value.sessionId === null) {
      error.value = '会话不存在或已关闭，请新建对话。'
      errorCode.value = 'chat_session_not_found'
      return false
    }
    await runTurn(lastUserText.value)
    return true
  }

  async function stop(): Promise<void> {
    if (phase.value !== 'streaming') {
      return
    }
    const sessionId = transcript.value.sessionId
    if (sessionId === null) {
      return
    }
    phase.value = 'stopping'
    try {
      await interruptChatSession(sessionId)
    } catch (reason) {
      // The stream keeps running; the user only sees why the stop request failed.
      applyFailure(reason)
    }
  }

  async function restoreActive(): Promise<boolean> {
    const stored = readActiveChat()
    if (stored === null) {
      return false
    }
    let info: ChatSessionInfo | null
    try {
      info = await getChatSession(stored.sessionId)
    } catch {
      return false
    }
    if (info === null || info.state === 'closed' || info.history_id === null) {
      forgetActiveChat()
      return false
    }
    let detail: HistoryDetail
    try {
      detail = await getHistory(info.history_id)
    } catch {
      forgetActiveChat()
      return false
    }
    transcript.value = {
      ...transcriptFromHistory(detail),
      sessionId: info.session_id,
      model: info.model,
      cwd: info.cwd,
    }
    historyId.value = info.history_id
    if (info.resumed && info.profile_snapshot !== null) {
      resumedFrom.value = {
        historyId: info.history_id,
        createdAt: detail.created_at,
        profileName: info.profile_name ?? info.profile_snapshot.name,
        model: info.profile_snapshot.model,
        effort: info.profile_snapshot.effort,
      }
    } else {
      resumedFrom.value = null
    }
    return true
  }

  async function resumeHistory(detail: HistoryDetail): Promise<ResumeOutcome> {
    if (busy.value) {
      return {
        ok: false,
        message: '当前会话仍在生成，请先停止或稍后重试。',
        code: 'chat_busy',
      }
    }
    if (
      historyId.value === detail.id &&
      transcript.value.sessionId !== null &&
      transcript.value.closed === null
    ) {
      return { ok: true, message: '', code: '' }
    }
    const previousSessionId = transcript.value.sessionId
    phase.value = 'opening'
    resetError()
    try {
      const info = await openChatSession({ history_id: detail.id })
      transcript.value = {
        ...transcriptFromHistory(detail),
        sessionId: info.session_id,
        model: info.model,
        cwd: info.cwd,
      }
      historyId.value = info.history_id ?? detail.id
      resumedFrom.value = {
        historyId: historyId.value,
        createdAt: detail.created_at,
        profileName: info.profile_name ?? detail.profile.name,
        model: info.profile_snapshot?.model ?? detail.profile.model,
        effort: info.profile_snapshot?.effort ?? detail.profile.effort,
      }
      rememberActiveChat()
      if (previousSessionId !== null && previousSessionId !== info.session_id) {
        try {
          await closeChatSession(previousSessionId)
        } catch {
          // The old session will be reaped by the backend; the new one stays authoritative.
        }
      }
      return { ok: true, message: '', code: '' }
    } catch (reason) {
      return failureOutcome(reason)
    } finally {
      if (phase.value === 'opening') {
        phase.value = 'idle'
      }
    }
  }

  async function newConversation(): Promise<void> {
    runCounter += 1
    activeController?.abort()
    activeController = null
    const sessionId = transcript.value.sessionId
    if (busy.value && sessionId !== null) {
      try {
        await interruptChatSession(sessionId)
      } catch {
        // Closing below is the authoritative reset.
      }
    }
    if (sessionId !== null) {
      try {
        await closeChatSession(sessionId)
      } catch {
        // A missing session is already gone; reset locally anyway.
      }
    }
    transcript.value = createTranscript()
    lastUserText.value = null
    historyId.value = null
    resumedFrom.value = null
    forgetActiveChat()
    phase.value = 'idle'
    resetError()
  }

  return {
    transcript,
    phase,
    error,
    errorCode,
    unauthorized,
    lastUserText,
    profileId,
    model,
    effort,
    historyId,
    resumedFrom,
    busy,
    opening,
    streaming,
    stopping,
    locked,
    canRetry,
    retryNeedsNewConversation,
    hasMessages,
    configure,
    selectModel,
    selectEffort,
    send,
    retry,
    stop,
    restoreActive,
    resumeHistory,
    newConversation,
  }
})
