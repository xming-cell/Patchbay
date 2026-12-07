export class ApiError extends Error {
  constructor(
    readonly code: string,
    message: string,
    readonly status: number,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

import { markUnauthorized } from './session'

export async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init)

  if (!response.ok) {
    let code = 'http_error'
    let message = `请求失败：${response.status}`
    try {
      const body = (await response.json()) as { code?: string; message?: string }
      code = body.code ?? code
      message = body.message ?? message
    } catch {
      // 非 JSON 响应体，保留默认错误信息
    }
    if (response.status === 401) {
      // 后端重启换 token 后旧 token 已废：清掉这一份，让外壳弹出粘贴框（017c T5）。
      const { setLocalToken } = await import('./profiles')
      setLocalToken(null)
      markUnauthorized()
    }
    throw new ApiError(code, message, response.status)
  }

  return (await response.json()) as T
}