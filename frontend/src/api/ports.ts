import { ApiError, requestJson } from './client'
import { getLocalToken } from './profiles'

export type PortProtocol = 'tcp' | 'udp'
export type AddressFamily = 'ipv4' | 'ipv6'

export interface PortRow {
  port: number
  protocol: PortProtocol
  family: AddressFamily
  address: string
  pid: number | null
  process_name: string
  cmdline: string
  restricted: boolean
}

export interface PortsSnapshot {
  supported: boolean
  platform: string
  generated_at: string
  rows: PortRow[]
}

async function call<T>(path: string): Promise<T> {
  const headers: Record<string, string> = {}
  const token = getLocalToken()
  if (token) {
    headers.Authorization = 'Bearer ' + token
  }
  try {
    return await requestJson<T>(path, { headers })
  } catch (error) {
    if (error instanceof ApiError) {
      throw error
    }
    const message = error instanceof Error ? error.message : '网络请求失败'
    throw new ApiError('network_error', message, 0)
  }
}

export function fetchPorts(): Promise<PortsSnapshot> {
  return call<PortsSnapshot>('/api/ports')
}
