import { ApiError, requestJson } from './client'
import { authHeaders } from './profiles'

export interface AppVersion {
  version: string
  packaged: boolean
}

export interface ShutdownResult {
  status: string
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  try {
    return await requestJson<T>(path, init)
  } catch (error) {
    if (error instanceof ApiError) {
      throw error
    }
    const message = error instanceof Error ? error.message : '网络请求失败'
    throw new ApiError('network_error', message, 0)
  }
}

/** Only the packaged build answers 200 here; dev mode has no runtime.json. */
export function fetchAppVersion(): Promise<AppVersion> {
  return call<AppVersion>('/api/app/version', { headers: authHeaders(false) })
}

export function requestShutdown(): Promise<ShutdownResult> {
  return call<ShutdownResult>('/api/app/shutdown', {
    method: 'POST',
    headers: authHeaders(false),
  })
}
