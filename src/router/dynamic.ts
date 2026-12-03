import type { RouteRecordRaw, Router } from 'vue-router'

import type { BackendRoute } from '@/types/auth'

/**
 * 后端 component 字符串与本地 Vue 页面组件的安全白名单。
 * 新增业务页面时需要在这里登记，禁止直接 import 后端传来的任意路径。
 */
const componentModules: Record<string, RouteRecordRaw['component']> = {
  'businessA/A': () => import('@/views/businessA/A.vue'),
}
// router.addRoute 会返回删除函数；保存它们用于退出登录时撤销权限路由。
const removeRouteCallbacks: Array<() => void> = []

/** 将后端组件标识转换为 Vue 的懒加载组件。 */
function resolveComponent(component: string): RouteRecordRaw['component'] {
  // 容忍后端传入开头斜杠或 .vue 后缀，统一成 businessA/A 格式。
  const normalized = component.replace(/^\/+|\.vue$/g, '')
  const loader = componentModules[normalized]

  if (!loader) {
    throw new Error(`后端路由组件未注册: ${component}`)
  }

  return loader
}

/** 把 Python 后端路由数据递归转换为 Vue Router 路由记录。 */
export function transformBackendRoutes(routes: BackendRoute[]): RouteRecordRaw[] {
  return routes.map((route) => {
    const record = {
      path: route.path,
      name: route.name,
      component: resolveComponent(route.component),
      meta: {
        // meta 会提供给页面标题、菜单和权限判断使用。
        title: route.title ?? route.name,
        icon: route.icon,
        hidden: route.hidden ?? false,
        requiresAuth: true,
      },
      // 只有后端确实返回这些字段时才添加，避免 Vue Router 类型冲突。
      ...(route.redirect ? { redirect: route.redirect } : {}),
      ...(route.children ? { children: transformBackendRoutes(route.children) } : {}),
    }

    return record as RouteRecordRaw
  })
}

/** 把转换后的权限路由注册到正在运行的 Router。 */
export function registerDynamicRoutes(router: Router, routes: BackendRoute[]): void {
  transformBackendRoutes(routes).forEach((route) => {
    removeRouteCallbacks.push(router.addRoute(route))
  })
}

/** 退出登录或权限失效时，删除本次登录期间添加的所有动态路由。 */
export function resetDynamicRoutes(): void {
  removeRouteCallbacks.splice(0).forEach((removeRoute) => removeRoute())
}
