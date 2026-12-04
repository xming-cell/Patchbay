import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { ApiError } from '../api/client'
import {
  listWorkspaces,
  type WorkspaceListing,
} from '../api/workspaces'

const RECENT_KEY = 'patchbay.recent-workspaces'
const RECENT_LIMIT = 5

function readRecent(): string[] {
  if (typeof window === 'undefined') {
    return []
  }
  try {
    const raw = window.localStorage.getItem(RECENT_KEY)
    if (!raw) {
      return []
    }
    const parsed: unknown = JSON.parse(raw)
    if (!Array.isArray(parsed)) {
      return []
    }
    return parsed.filter((item): item is string => typeof item === 'string').slice(0, RECENT_LIMIT)
  } catch {
    return []
  }
}

function persistRecent(paths: string[]): void {
  if (typeof window === 'undefined') {
    return
  }
  try {
    window.localStorage.setItem(RECENT_KEY, JSON.stringify(paths))
  } catch {
    // A blocked storage backend only loses the convenience list.
  }
}

function messageOf(reason: unknown): string {
  if (reason instanceof ApiError) {
    return reason.message
  }
  return reason instanceof Error ? reason.message : '无法读取目录'
}

export const useWorkspacesStore = defineStore('workspaces', () => {
  const current = ref<string | null>(null)
  const listing = ref<WorkspaceListing | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)
  const unauthorized = ref(false)
  const recent = ref<string[]>(readRecent())

  const currentName = computed(() => {
    const path = current.value
    if (!path) {
      return null
    }
    const parts = path.split(/[\\/]/).filter(Boolean)
    return parts.length > 0 ? parts[parts.length - 1] ?? path : path
  })

  function remember(path: string): void {
    recent.value = [path, ...recent.value.filter((item) => item !== path)].slice(0, RECENT_LIMIT)
    persistRecent(recent.value)
  }

  async function browse(path?: string | null): Promise<WorkspaceListing | null> {
    loading.value = true
    error.value = null
    unauthorized.value = false
    try {
      const result = await listWorkspaces(path ?? null)
      listing.value = result
      return result
    } catch (reason) {
      error.value = messageOf(reason)
      unauthorized.value = reason instanceof ApiError && reason.status === 401
      return null
    } finally {
      loading.value = false
    }
  }

  function choose(path: string): void {
    current.value = path
    remember(path)
  }

  return {
    current,
    currentName,
    listing,
    loading,
    error,
    unauthorized,
    recent,
    browse,
    choose,
  }
})
