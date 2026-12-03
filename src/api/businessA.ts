import request from '@/infrastructure/request'
import type { PageResult } from '@/types/api'

export interface UserCustomer {
  id: string | number
  name: string
}

export interface UserPageQuery {
  pageNum: number
  pageSize: number
  keyword?: string
}

/** POST 参数使用 data 传递。 */
export function userPages(query: UserPageQuery): Promise<PageResult<UserCustomer>> {
  return request({
    url: 'system/userCustomer/pages',
    method: 'post',
    data: query,
  })
}

/** GET 参数使用 params 传递。 */
export function userCustomerSelectList(
  params?: Record<string, string | number>,
): Promise<UserCustomer[]> {
  return request({
    url: 'system/userCustomer/select/list',
    method: 'get',
    params,
  })
}
