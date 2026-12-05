import { removeToken } from '@/infrastructure/token'

type LoginRedirectHandler = (redirectPath: string) => Promise<void>

// Vue Router 跳转由 main.ts 注入，避免认证模块直接依赖具体 Router 实例。
let loginRedirectHandler: LoginRedirectHandler | null = null

/** 在应用启动时注册“返回登录页”的具体实现。 */
export function setLoginRedirectHandler(handler: LoginRedirectHandler): void {
  loginRedirectHandler = handler
}

/** 清除失效 Token，并跳转登录页，同时保留用户当前访问地址。 */
export async function redirectToLogin(): Promise<void> {
  removeToken()
  if (window.location.pathname === '/login') {
    return
  }

  const currentPath = `${window.location.pathname}${window.location.search}`
  await loginRedirectHandler?.(currentPath)
}
