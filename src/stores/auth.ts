import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import { loginApi } from '@/api/auth'
import { getToken, removeToken, setToken } from '@/infrastructure/token'
import type { LoginRequest, UserInfo } from '@/types/auth'

/**
 * 全局认证状态仓库。
 * 页面只和这个 Store 交互，不直接操作 Token 或认证接口。
 */
export const useAuthStore = defineStore('auth', () => {
  // 刷新浏览器后，从本地 Token 恢复“已登录”状态。
  const token = ref<string | null>(getToken())
  // 当前用户资料只保存在内存中，后续可增加 /auth/me 接口恢复。
  const user = ref<UserInfo | null>(null)
  const isAuthenticated = computed(() => Boolean(token.value))
  const roles = computed(() => user.value?.roles ?? [])
  const permissions = computed(() => user.value?.permissions ?? [])

  /** 提交账号密码，并保存后端返回的用户信息和唯一 Token。 */
  async function login(payload: LoginRequest): Promise<void> {
    const response = await loginApi(payload)
    token.value = response.access_token
    user.value = response.user
    setToken(response.access_token)
  }

  /** 清空内存状态和本地 Token，完成前端退出登录。 */
  function logout(): void {
    token.value = null
    user.value = null
    removeToken()
  }

  return {
    token,
    user,
    roles,
    permissions,
    isAuthenticated,
    login,
    logout,
  }
})
