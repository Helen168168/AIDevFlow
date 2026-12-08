/** Python 后端返回的当前登录用户信息。 */
export interface UserInfo {
  /** 用户主键兼容数字 ID 和 UUID 字符串。 */
  id: string | number
  /** 登录账号。 */
  username: string
  /** 页面上显示的用户昵称，后端可不返回。 */
  display_name?: string
  /** 用户拥有的角色编码。 */
  roles?: string[]
  /** 用户拥有的细粒度权限编码。 */
  permissions?: string[]
}

/** 登录表单提交给后端的数据。 */
export interface LoginRequest {
  username: string
  password: string
  uuid: string | null
  captcha: string
}

/** 登录成功后 Python 后端需要返回的数据。 */
export interface LoginResponse {
  /** 登录与刷新共用的唯一 Token。 */
  access_token: string
  access_token_expire_time: string
  session_uuid: string
  user: UserInfo
}

export interface CaptchaResponse {
  is_enabled: boolean
  expire_seconds: number
  uuid: string
  image: string
}

/** 使用当前 Token 刷新成功后返回的数据。 */
export interface RefreshTokenResponse {
  access_token: string
}

/** Python 后端返回的一条权限路由配置。 */
export interface BackendRoute {
  /** 浏览器访问路径，例如 /business-a。 */
  path: string
  /** 全局唯一的路由名称。 */
  name: string
  /** 前端组件白名单标识，不是任意文件路径。 */
  component: string
  redirect?: string
  title?: string
  icon?: string
  hidden?: boolean
  permissions?: string[]
  roles?: string[]
  alwaysShow?: boolean
  noCache?: boolean
  affix?: boolean
  activeMenu?: string
  breadcrumb?: boolean
  children?: BackendRoute[]
}
