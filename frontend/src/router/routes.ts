import type { RouteRecordRaw } from 'vue-router'

/** 不依赖登录状态和权限的静态公共路由。 */
export const constantRoutes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/architectures',
    meta: { public: true },
  },
  {
    path: '/architectures',
    name: 'architecture-gallery',
    component: () => import('@/views/architecture/architectureGalleryView.vue'),
    meta: { public: true, title: '系统架构图集' },
  },
  {
    path: '/backend-architecture',
    name: 'backend-architecture',
    component: () => import('@/views/architecture/backendArchitectureView.vue'),
    meta: { public: true, title: '后端架构图' },
  },
  {
    path: '/token-analysis',
    name: 'token-analysis',
    component: () => import('@/views/tokenAnalysis/tokenAnalysisView.vue'),
    meta: { title: 'Token 分析中心', requiresAuth: true },
  },
  {
    path: '/code-review',
    name: 'code-review',
    component: () => import('@/views/codeReview/codeReviewView.vue'),
    meta: { title: '代码审查', requiresAuth: true },
  },
  {
    path: '/code-review/:taskId',
    name: 'code-review-detail',
    component: () => import('@/views/codeReview/codeReviewDetailView.vue'),
    meta: { title: '代码审查详情', requiresAuth: true, hidden: true },
  },
  {
    path: '/code-review/:taskId',
    name: 'code-review-detail',
    component: () => import('@/views/codeReview/codeReviewDetailView.vue'),
    meta: { title: '代码审查详情', requiresAuth: true, hidden: true },
  },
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
