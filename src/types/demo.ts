export interface Personnel {
  id: number
  name: string
  department: string
  role: string
  status: 'enabled' | 'disabled'
  email: string
}

export interface PersonnelQuery {
  pageNum: number
  pageSize: number
  keyword?: string
}

export interface RouteRoleConfig {
  key: string
  title: string
  path: string
  component: string
  roles: string[]
}
