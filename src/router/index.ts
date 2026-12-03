import { createRouter, createWebHistory } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

import { registerDynamicRoutes, resetDynamicRoutes } from './dynamic'

// 静态路由只放无需后端权限数据也能访问的页面。
const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/login/LoginView.vue'),
      meta: { public: true, title: '登录' },
    },
    {
      // 所有未匹配地址最终进入 404；动态路由加载后会优先匹配具体地址。
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('@/views/error/NotFoundView.vue'),
      meta: { title: '页面不存在' },
    },
  ],
})

/**
 * 全局导航守卫：校验登录状态，并在首次进入系统时加载动态权限路由。
 */
router.beforeEach(async (to) => {
  const authStore = useAuthStore()

  // 已登录用户再次打开登录页时，直接返回系统首页。
  if (to.name === 'login' && authStore.isAuthenticated) return '/'
  // public 页面不需要登录，例如登录页。
  if (to.meta.public) return true

  // 未登录访问受保护页面：记录原地址，登录成功后再返回。
  if (!authStore.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  // 刷新浏览器后 Router 会丢失动态路由，因此需要从后端重新加载一次。
  if (!authStore.routesLoaded) {
    try {
      const routes = await authStore.loadRoutes()
      registerDynamicRoutes(router, routes)

      // addRoute 后重新进入当前地址，让 Router 使用刚注册的新路由重新匹配。
      if (to.path === '/') return routes[0]?.path ?? { name: 'not-found' }
      return { path: to.fullPath, replace: true }
    } catch {
      // 权限路由加载失败通常表示登录状态无效，清理后回到登录页。
      resetDynamicRoutes()
      authStore.logout()
      return { name: 'login', query: { redirect: to.fullPath } }
    }
  }

  // 根地址默认跳转到后端返回的第一个有权页面。
  if (to.path === '/') return authStore.routes[0]?.path ?? { name: 'not-found' }
  return true
})

// 每次导航结束后，根据路由标题更新浏览器标签页标题。
router.afterEach((to) => {
  document.title = to.meta.title ? `${String(to.meta.title)} - AI 内容增长系统` : 'AI 内容增长系统'
})

export default router
