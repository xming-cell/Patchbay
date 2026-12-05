import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { ApiError } from '../api/client'
import {
  archiveHistory,
  getHistory,
  listHistory,
  unarchiveHistory,
  type HistoryDetail,
  type HistorySummary,
} from '../api/history'
import { useChatStore } from './chat'

function messageOf(reason: unknown): string {
  if (reason instanceof ApiError) {
    return reason.message
  }
  return reason instanceof Error ? reason.message : '请求失败'
}

export const useHistoryStore = defineStore('history', () => {
  const items = ref<HistorySummary[]>([])
  const archived = ref(false)
  const loading = ref(false)
  const error = ref<string | null>(null)
  const selected = ref<HistoryDetail | null>(null)
  const detailLoading = ref(false)
  const detailError = ref<string | null>(null)
  const pendingId = ref<string | null>(null)
  const resuming = ref(false)
  const resumeError = ref<string | null>(null)
  const resumeErrorCode = ref<string | null>(null)
  const hasSelection = computed(() => selected.value !== null)

  async function load(): Promise<void> {
    loading.value = true
    error.value = null
    try {
      const response = await listHistory({ archived: archived.value })
      items.value = response.items
    } catch (reason) {
      error.value = messageOf(reason)
    } finally {
      loading.value = false
    }
  }

  function clearSelection(): void {
    selected.value = null
    detailError.value = null
    resumeError.value = null
    resumeErrorCode.value = null
  }

  async function setArchived(value: boolean): Promise<void> {
    if (archived.value === value) {
      return
    }
    archived.value = value
    clearSelection()
    await load()
  }

  async function select(id: string): Promise<boolean> {
    if (selected.value?.id === id) {
      return true
    }
    detailLoading.value = true
    detailError.value = null
    resumeError.value = null
    resumeErrorCode.value = null
    try {
      selected.value = await getHistory(id)
      return true
    } catch (reason) {
      selected.value = null
      detailError.value = messageOf(reason)
      return false
    } finally {
      detailLoading.value = false
    }
  }

  async function toggleArchive(id: string, nextArchived: boolean): Promise<void> {
    if (pendingId.value !== null) {
      return
    }
    pendingId.value = id
    error.value = null
    try {
      if (nextArchived) {
        await archiveHistory(id)
      } else {
        await unarchiveHistory(id)
      }
      await load()
      if (selected.value?.id === id) {
        if (nextArchived === archived.value) {
          clearSelection()
        } else {
          selected.value = { ...selected.value, archived: nextArchived }
        }
      }
    } catch (reason) {
      error.value = messageOf(reason)
    } finally {
      pendingId.value = null
    }
  }

  async function archive(id: string): Promise<void> {
    await toggleArchive(id, true)
  }

  async function unarchive(id: string): Promise<void> {
    await toggleArchive(id, false)
  }

  async function resume(): Promise<boolean> {
    if (selected.value === null || resuming.value) {
      return false
    }
    const detail = selected.value
    resuming.value = true
    resumeError.value = null
    resumeErrorCode.value = null
    try {
      const outcome = await useChatStore().resumeHistory(detail)
      if (!outcome.ok) {
        resumeError.value = outcome.message
        resumeErrorCode.value = outcome.code
        return false
      }
      selected.value = { ...detail, archived: false }
      return true
    } finally {
      resuming.value = false
    }
  }

  return {
    items,
    archived,
    loading,
    error,
    selected,
    detailLoading,
    detailError,
    pendingId,
    resuming,
    resumeError,
    resumeErrorCode,
    hasSelection,
    load,
    setArchived,
    select,
    archive,
    unarchive,
    resume,
    clearSelection,
  }
})
