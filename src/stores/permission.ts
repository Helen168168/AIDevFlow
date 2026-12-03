import { defineStore } from 'pinia'
import { ref, shallowRef } from 'vue'
import type { RouteRecordRaw, Router } from 'vue-router'

import { getRoutersApi } from '@/api/menu'
import {
  filterDynamicRoutes,
  registerRouteRecords,
  resetDynamicRoutes,
  transformBackendRoutes,
} from '@/router/dynamic'
import { constantRoutes, dynamicRoutes } from '@/router/routes'
import type { BackendRoute } from '@/types/auth'

export const usePermissionStore = defineStore('permission', () => {
  const loaded = ref(false)
  const backendRoutes = ref<BackendRoute[]>([])
  const accessRoutes = shallowRef<RouteRecordRaw[]>([])
  const sidebarRoutes = shallowRef<RouteRecordRaw[]>([...constantRoutes])

  /** 获取后端菜单、过滤前端权限路由，并注册到 Router。 */
  async function generateRoutes(
    router: Router,
    roles: string[] = [],
    permissions: string[] = [],
  ): Promise<RouteRecordRaw[]> {
    const menuRoutes = await getRoutersApi()
    const convertedRoutes = transformBackendRoutes(menuRoutes)
    const filteredRoutes = filterDynamicRoutes(dynamicRoutes, roles, permissions)
    const routes = [...convertedRoutes, ...filteredRoutes]

    registerRouteRecords(router, routes)
    backendRoutes.value = menuRoutes
    accessRoutes.value = routes
    sidebarRoutes.value = [...constantRoutes, ...convertedRoutes]
    loaded.value = true
    return routes
  }

  /** 退出登录或切换账号时清理旧权限路由。 */
  function resetRoutes(): void {
    resetDynamicRoutes()
    loaded.value = false
    backendRoutes.value = []
    accessRoutes.value = []
    sidebarRoutes.value = [...constantRoutes]
  }

  return {
    loaded,
    backendRoutes,
    accessRoutes,
    sidebarRoutes,
    generateRoutes,
    resetRoutes,
  }
})
