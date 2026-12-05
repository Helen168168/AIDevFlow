import type { RouteRecordRaw, Router } from 'vue-router'

import type { BackendRoute } from '@/types/auth'

// Vite 在构建时扫描全部业务页面，后端 component 必须对应 views 下的真实路径。
const viewModules = import.meta.glob('../views/**/*.vue')
const removeRouteCallbacks: Array<() => void> = []

/** 将后端组件路径转换为本地 Vue 懒加载组件。 */
function loadView(component: string): RouteRecordRaw['component'] {
  const normalized = component.replace(/^\/+|\.vue$/g, '')
  const loader = viewModules[`../views/${normalized}.vue`]

  if (!loader) {
    throw new Error(`后端路由组件不存在: ${component}`)
  }
  return loader as RouteRecordRaw['component']
}

/** 将后端菜单树递归转换为 Vue Router 路由。 */
export function transformBackendRoutes(routes: BackendRoute[]): RouteRecordRaw[] {
  return routes.map((route) => {
    const record = {
      path: route.path,
      name: route.name,
      component: loadView(route.component),
      meta: {
        title: route.title ?? route.name,
        icon: route.icon,
        hidden: route.hidden ?? false,
        alwaysShow: route.alwaysShow ?? false,
        noCache: route.noCache ?? false,
        affix: route.affix ?? false,
        activeMenu: route.activeMenu,
        breadcrumb: route.breadcrumb ?? true,
        requiresAuth: true,
      },
      ...(route.redirect ? { redirect: route.redirect } : {}),
      ...(route.children?.length ? { children: transformBackendRoutes(route.children) } : {}),
    }

    return record as RouteRecordRaw
  })
}

function hasAny(source: string[], targets: unknown): boolean {
  if (!Array.isArray(targets)) {
    return false
  }
  return targets.some((item) => typeof item === 'string' && source.includes(item))
}

/** 根据角色或权限过滤前端动态路由。 */
export function filterDynamicRoutes(
  routes: RouteRecordRaw[],
  roles: string[],
  permissions: string[],
): RouteRecordRaw[] {
  return routes.reduce<RouteRecordRaw[]>((result, route) => {
    const routeRoles = route.meta?.roles
    const routePermissions = route.meta?.permissions
    let allowed = true
    if (routePermissions) {
      allowed = permissions.includes('*:*:*') || hasAny(permissions, routePermissions)
    } else if (routeRoles) {
      allowed = roles.includes('admin') || hasAny(roles, routeRoles)
    }

    if (!allowed) {
      return result
    }

    const copy = { ...route }
    if (route.children) {
      copy.children = filterDynamicRoutes(route.children, roles, permissions)
    }
    result.push(copy)
    return result
  }, [])
}

/** 注册路由并保存移除函数，退出登录时可彻底清理。 */
export function registerRouteRecords(router: Router, routes: RouteRecordRaw[]): void {
  routes.forEach((route) => removeRouteCallbacks.push(router.addRoute(route)))
}

export function resetDynamicRoutes(): void {
  removeRouteCallbacks.splice(0).forEach((removeRoute) => removeRoute())
}
