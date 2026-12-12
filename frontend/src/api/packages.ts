import { ApiError, requestJson } from './client'
import { getLocalToken } from './profiles'

export type PackageEcosystem = 'node' | 'python' | 'windows' | 'rust' | 'go'
export type PackageManager =
  | 'npm'
  | 'pnpm'
  | 'yarn'
  | 'pip'
  | 'uv'
  | 'winget'
  | 'scoop'
  | 'cargo'
  | 'go'
export type PackageManagerState = 'available' | 'not_installed' | 'error'

export interface PackageRow {
  name: string
  version: string
  manager: PackageManager
  install_location: string
  source?: 'windows' | 'wsl'
  distro?: string
}

export interface PackageManagerStatus {
  manager: PackageManager
  state: PackageManagerState
  message: string
}

export interface PackageEcosystemSnapshot {
  ecosystem: PackageEcosystem
  packages: PackageRow[]
  managers: PackageManagerStatus[]
  source?: 'windows' | 'wsl'
  distro?: string
}

export interface PackagesSnapshot {
  generated_at: string
  cached: boolean
  ecosystems: PackageEcosystemSnapshot[]
  warnings?: string[]
}

export interface FetchPackagesOptions {
  refresh?: boolean
  retryManager?: PackageManager
}

export async function fetchPackages(
  options: FetchPackagesOptions = {},
): Promise<PackagesSnapshot> {
  const params = new URLSearchParams()
  if (options.refresh) {
    params.set('refresh', 'true')
  }
  if (options.retryManager) {
    params.set('retry_manager', options.retryManager)
  }
  const query = params.size > 0 ? '?' + params.toString() : ''
  const headers: Record<string, string> = {}
  const token = getLocalToken()
  if (token) {
    headers.Authorization = 'Bearer ' + token
  }
  try {
    return await requestJson<PackagesSnapshot>('/api/packages' + query, { headers })
  } catch (error) {
    if (error instanceof ApiError) {
      throw error
    }
    const message = error instanceof Error ? error.message : '网络请求失败'
    throw new ApiError('network_error', message, 0)
  }
}
