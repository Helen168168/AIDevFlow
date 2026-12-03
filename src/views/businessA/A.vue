<script setup lang="ts">
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'
import { usePermissionStore } from '@/stores/permission'

defineOptions({ name: 'BusinessAView' })

const router = useRouter()
const authStore = useAuthStore()
const permissionStore = usePermissionStore()

/** 清理权限路由和登录状态，然后使用 Vue Router 返回登录页。 */
async function logout(): Promise<void> {
  permissionStore.resetRoutes()
  authStore.logout()
  await router.replace('/login')
}
</script>

<template>
  <main class="business-a-view">
    <section>
      <p>AI CONTENT GROWTH</p>
      <h1>内容增长工作台</h1>
      <span>登录与动态路由已就绪。</span>
    </section>
    <ElButton @click="logout">退出登录</ElButton>
  </main>
</template>

<style scoped lang="scss">
.business-a-view {
  min-height: 100vh;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  padding: 48px;

  p {
    color: #2563eb;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.14em;
  }

  h1 {
    margin: 8px 0;
    font-size: 32px;
  }

  span {
    color: #64748b;
  }
}
</style>
