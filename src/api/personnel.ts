import request from '@/infrastructure/request'
import type { PageResult } from '@/types/api'
import type { Personnel, PersonnelQuery } from '@/types/demo'

export function personnelPages(data: PersonnelQuery): Promise<PageResult<Personnel>> {
  return request({
    url: 'system/personnel/pages',
    method: 'post',
    data,
  })
}
