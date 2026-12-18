import request from '@/infrastructure/request'
import type { BackendRoute } from '@/types/auth'

/** 获取当前用户有权访问的后端菜单路由。 */
export function getRoutersApi(): Promise<BackendRoute[]> {
  return request({
    url: 'auth/routes',
    method: 'get',
  })
}
