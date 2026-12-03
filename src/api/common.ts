import request from '@/infrastructure/request'
import type { RefreshTokenResponse } from '@/types/auth'

/** 使用当前请求实例调用刷新 Token 接口。 */
export const refreshTokenApi = (): Promise<RefreshTokenResponse> => {
  return request({
    url: 'auth/refresh',
    method: 'post',
  })
}
