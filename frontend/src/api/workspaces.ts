import { requestJson } from './client'
import { authHeaders } from './profiles'

export interface WorkspaceEntry {
  name: string
  path: string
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

export function listWorkspaces(path?: string | null): Promise<WorkspaceListing> {
  const query = path ? '?path=' + encodeURIComponent(path) : ''
  return requestJson<WorkspaceListing>('/api/workspaces' + query, {
    headers: authHeaders(false),
  })
}
