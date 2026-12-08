import type { AxiosInstance, AxiosResponse, InternalAxiosRequestConfig } from 'axios'

import { refreshTokenApi } from '@/api/common'

import { getToken, setToken } from '@/infrastructure/token'

import { redirectToLogin } from './loginRedirect'

// 标记请求是否已经刷新并重试过，防止 401 无限循环。
export interface RetryRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean
}

// 并发请求同时过期时，共同等待同一个刷新任务。
let refreshTask: Promise<void> | null = null

/** 刷新 Token、更新请求头，并使用原来的 service 重放失败请求。 */
export async function refreshToken(
  config: RetryRequestConfig,
  service: AxiosInstance,
): Promise<AxiosResponse> {
  if (config._retry) {
    await redirectToLogin()
    throw new Error('登录状态已失效，请重新登录')
  }

  config._retry = true

  try {
    refreshTask ??= (async () => {
      if (!getToken()) {
        throw new Error('缺少 Token')
      }

      // 接口地址和请求方式由 api/common.ts 维护。
      const result = await refreshTokenApi()
      if (!result.access_token) {
        throw new Error('Token 刷新失败')
      }

      setToken(result.access_token)
    })().finally(() => {
      refreshTask = null
    })

    await refreshTask

    // 通过 getToken 取得刚更新的 Token，再重放原请求。
    const newToken = getToken()
    if (!newToken) {
      throw new Error('Token 更新失败')
    }

    config.headers.Authorization = `Bearer ${newToken}`
    return service(config)
  } catch (error) {
    await redirectToLogin()
    throw error
  }
}
