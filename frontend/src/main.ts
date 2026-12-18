import { createApp, type Component } from 'vue'
import {
  ElAlert,
  ElButton,
  ElCheckbox,
  ElCheckboxGroup,
  ElCol,
  ElCollapse,
  ElCollapseItem,
  ElDatePicker,
  ElDialog,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElLink,
  ElOption,
  ElPagination,
  ElProgress,
  ElRow,
  ElSelect,
  ElSwitch,
  ElTabPane,
  ElTable,
  ElTableColumn,
  ElTabs,
  ElTag,
} from 'element-plus'

import App from './App.vue'
import { setLoginRedirectHandler } from './infrastructure/request/loginRedirect'
import router from './router'
import { useAuthStore } from './stores/auth'
import pinia from './stores'
import { usePermissionStore } from './stores/permission'

import 'element-plus/dist/index.css'
import './styles/index.scss'

// 创建 Vue 根应用与全局 Pinia 状态容器。
// ESLint Project Service 无法解析 Vue SFC 的生成类型，这里收窄为 Vue 根组件类型。
const app = createApp(App as Component)

// 插件注册顺序：Pinia 必须早于 Router，因为导航守卫会读取认证 Store。
app.use(pinia)

// 将会话失效后的跳转行为注入 Axios 层，避免 Axios 与 Router 形成循环依赖。
setLoginRedirectHandler(async (redirectPath) => {
  // 先同步清理内存状态与动态权限路由，再进入登录页。
  usePermissionStore(pinia).resetRoutes()
  useAuthStore(pinia).logout()

  await router.replace({
    name: 'login',
    query: { redirect: redirectPath },
  })
})

// 全局路由守卫依赖已经激活的 Pinia，因此在 app.use(pinia) 后加载。
await import('./permission')

app.use(router)
// 仅注册实际使用的 Element Plus 组件，便于 Rollup 移除未使用代码。
;[
  ElAlert,
  ElButton,
  ElCheckbox,
  ElCheckboxGroup,
  ElCol,
  ElCollapse,
  ElCollapseItem,
  ElDatePicker,
  ElDialog,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElLink,
  ElOption,
  ElPagination,
  ElProgress,
  ElRow,
  ElSelect,
  ElSwitch,
  ElTabPane,
  ElTable,
  ElTableColumn,
  ElTabs,
  ElTag,
].forEach((component) => app.use(component))
// 将 Vue 应用挂载到 index.html 的 #app 节点。
app.mount('#app')
