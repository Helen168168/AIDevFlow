import request from '@/infrastructure/request'
import type { RouteRoleConfig } from '@/types/demo'

export function getRouteRoleConfigs(): Promise<RouteRoleConfig[]> {
  return request({
    url: 'system/routes/config',
    method: 'get',
  })
}

export function saveRouteRoleConfigs(data: RouteRoleConfig[]): Promise<RouteRoleConfig[]> {
  return request({
    url: 'system/routes/config',
    method: 'put',
    data,
  })
}
