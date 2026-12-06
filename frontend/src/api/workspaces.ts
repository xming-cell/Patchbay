import { requestJson } from './client'
import { authHeaders } from './profiles'

export type WorkspaceEntryKind = 'dir' | 'file'

export interface WorkspaceEntry {
  name: string
  path: string
  kind: WorkspaceEntryKind
}

export interface WorkspaceShortcut {
  name: string
  path: string
}

export interface WorkspaceListing {
  path: string
  parent: string | null
  entries: WorkspaceEntry[]
  shortcuts: WorkspaceShortcut[]
}

export function listWorkspaces(path?: string | null, includeFiles = false): Promise<WorkspaceListing> {
  const parts: string[] = []
  if (path) {
    parts.push('path=' + encodeURIComponent(path))
  }
  if (includeFiles) {
    parts.push('include_files=true')
  }
  const query = parts.length > 0 ? '?' + parts.join('&') : ''
  return requestJson<WorkspaceListing>('/api/workspaces' + query, {
    headers: authHeaders(false),
  })
}
