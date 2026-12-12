import { ApiError, requestJson } from './client'
import { getLocalToken } from './profiles'

export type PortProtocol = 'tcp' | 'udp'
export type AddressFamily = 'ipv4' | 'ipv6'
export type RiskLevel = 'safe' | 'caution' | 'blocked'

export interface WslApp {
  distro: string
  pid: number
  name: string
  cmdline: string
  exe: string
  username: string
}

export interface PortRow {
  port: number
  protocol: PortProtocol
  family: AddressFamily
  address: string
  pid: number | null
  process_name: string
  cmdline: string
  exe: string
  username: string
  ppid: number | null
  parent_name: string
  create_time: number
  connections: number | null
  is_patchbay: boolean
  is_self: boolean
  is_wsl_relay: boolean
  wsl: WslApp | null
  restricted: boolean
  risk_level: RiskLevel
  risk_reason: string
  source?: 'windows' | 'wsl'
  distro?: string
}

export interface PortsSnapshot {
  supported: boolean
  platform: string
  generated_at: string
  rows: PortRow[]
  warnings?: string[]
}

export interface KillResult {
  pid: number
  killed: boolean
}

export interface WslKillResult {
  distro: string
  pid: number
  killed: boolean
}

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  const token = getLocalToken()
  if (token) {
    headers.Authorization = 'Bearer ' + token
  }
  try {
    return await requestJson<T>(path, { ...init, headers })
  } catch (error) {
    if (error instanceof ApiError) {
      throw error
    }
    const message = error instanceof Error ? error.message : '网络请求失败'
    throw new ApiError('network_error', message, 0)
  }
}

export function fetchPorts(refresh = false): Promise<PortsSnapshot> {
  const query = refresh ? '?refresh=true' : ''
  return call<PortsSnapshot>('/api/ports' + query)
}

export function killPortProcess(pid: number, createTime: number): Promise<KillResult> {
  return call<KillResult>('/api/ports/kill', {
    method: 'POST',
    body: JSON.stringify({ pid, create_time: createTime }),
  })
}

export function killWslProcess(distro: string, pid: number, port: number): Promise<WslKillResult> {
  return call<WslKillResult>('/api/ports/wsl-kill', {
    method: 'POST',
    body: JSON.stringify({ distro, pid, port }),
  })
}
