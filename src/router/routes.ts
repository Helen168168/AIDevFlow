import type { RouteRecordRaw } from 'vue-router'

/** 不依赖登录状态和权限的静态公共路由。 */
export const constantRoutes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/login/loginView.vue'),
    meta: { public: true, title: '登录', hidden: true },
  },
  {
    path: '/401',
    name: 'unauthorized',
    component: () => import('@/views/error/unauthorizedView.vue'),
    meta: { title: '无权访问', hidden: true },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/error/notFoundView.vue'),
    meta: { title: '页面不存在', hidden: true },
  },
]

/**
 * 前端定义的权限路由，适合详情、编辑等不由后端菜单直接返回的页面。
 * permissions 或 roles 命中任意一项即可注册。
 */
export const dynamicRoutes: RouteRecordRaw[] = []
