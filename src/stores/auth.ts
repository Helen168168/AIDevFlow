import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import { getRoutesApi, loginApi } from '@/api/auth'
import { getToken, removeToken, setToken } from '@/infrastructure/token'
import type { BackendRoute, LoginRequest, UserInfo } from '@/types/auth'

/**
 * 全局认证状态仓库。
 * 页面只和这个 Store 交互，不直接操作 Token 或认证接口。
 */
export const useAuthStore = defineStore('auth', () => {
  // 刷新浏览器后，从本地 Token 恢复“已登录”状态。
  const token = ref<string | null>(getToken())
  // 当前用户资料只保存在内存中，后续可增加 /auth/me 接口恢复。
  const user = ref<UserInfo | null>(null)
  // 后端根据当前用户权限返回的原始路由配置。
  const routes = ref<BackendRoute[]>([])
  // 防止每次导航都重复请求和注册动态路由。
  const routesLoaded = ref(false)
  const isAuthenticated = computed(() => Boolean(token.value))

  /** 提交账号密码，并保存后端返回的用户信息和唯一 Token。 */
  async function login(payload: LoginRequest): Promise<void> {
    const response = await loginApi(payload)
    token.value = response.token
    user.value = response.user
    // 新账号登录后必须重新获取该账号的权限路由。
    routes.value = []
    routesLoaded.value = false
    setToken(response.token)
  }

  /** 从 Python 后端加载当前用户的权限路由。 */
  async function loadRoutes(): Promise<BackendRoute[]> {
    const backendRoutes = await getRoutesApi()
    routes.value = backendRoutes
    routesLoaded.value = true
    return backendRoutes
  }

  /** 清空内存状态和本地 Token，完成前端退出登录。 */
  function logout(): void {
    token.value = null
    user.value = null
    routes.value = []
    routesLoaded.value = false
    removeToken()
  }

  return {
    token,
    user,
    routes,
    routesLoaded,
    isAuthenticated,
    login,
    loadRoutes,
    logout,
  }
})
