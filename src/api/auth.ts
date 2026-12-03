import request from '@/infrastructure/request'
import type { LoginRequest, LoginResponse } from '@/types/auth'

/** 登录；request 已经统一解析响应，因此直接返回 data。 */
export function loginApi(data: LoginRequest): Promise<LoginResponse> {
  return request({
    url: 'auth/login',
    method: 'post',
    data,
    notNeedToken: true,
  })
}
