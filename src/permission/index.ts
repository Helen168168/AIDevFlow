import router from '@/router'
import { useAuthStore } from '@/stores/auth'
import { usePermissionStore } from '@/stores/permission'

router.beforeEach(async (to) => {
  const authStore = useAuthStore()
  const permissionStore = usePermissionStore()

  if (to.meta.public) {
    if (authStore.isAuthenticated && !permissionStore.loaded) {
      try {
        await permissionStore.generateRoutes(router, authStore.roles, authStore.permissions)
      } catch {
        permissionStore.resetRoutes()
        authStore.logout()
      }
    }
    return true
  }

  if (!authStore.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  if (to.path === '/login') {
    return '/'
  }

  if (!permissionStore.loaded) {
    try {
      const routes = await permissionStore.generateRoutes(
        router,
        authStore.roles,
        authStore.permissions,
      )

      if (to.path === '/') {
        return routes[0]?.path ?? { name: 'not-found' }
      }
      return { path: to.fullPath, replace: true }
    } catch {
      permissionStore.resetRoutes()
      authStore.logout()
      return { name: 'login', query: { redirect: to.fullPath } }
    }
  }

  if (to.path === '/') {
    return permissionStore.accessRoutes[0]?.path ?? { name: 'not-found' }
  }
  return true
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${String(to.meta.title)} - AI + 人协同框架` : 'AI + 人协同框架'
})

router.onError((error) => {
  console.error('[Router Error]', error)
})
