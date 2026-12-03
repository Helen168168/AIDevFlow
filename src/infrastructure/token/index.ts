// localStorage 中只保存一个 Token，登录和刷新成功时都覆盖这个值。
const TOKEN_KEY = 'ai-content-growth-token'

/** 获取当前 Token。 */
export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

/** 保存或更新当前 Token。 */
export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token)
}

/** 退出登录或刷新失败时删除 Token。 */
export function removeToken(): void {
  localStorage.removeItem(TOKEN_KEY)
}
