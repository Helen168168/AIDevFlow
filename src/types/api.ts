/** Python 后端所有 JSON 接口统一使用的响应结构。 */
export interface ApiResponse<T> {
  code: number
  msg: string
  data: T
}

/** 分页接口常用返回结构。 */
export interface PageResult<T> {
  records: T[]
  total: number
}
