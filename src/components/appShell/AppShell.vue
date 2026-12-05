<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'
import { usePermissionStore } from '@/stores/permission'

defineOptions({ name: 'AppShell' })

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const permissionStore = usePermissionStore()
const menuRoutes = computed(() => permissionStore.accessRoutes.filter((item) => !item.meta?.hidden))

async function logout(): Promise<void> {
  permissionStore.resetRoutes()
  authStore.logout()
  await router.replace('/login')
}
</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <RouterLink class="brand" to="/">
        <span class="brand__mark">AI</span>
        <span><strong>增长控制台</strong><small>权限验证环境</small></span>
      </RouterLink>
      <nav class="nav">
        <RouterLink
          v-for="item in menuRoutes"
          :key="String(item.name)"
          :to="item.path"
          :class="{ active: route.path === item.path }"
        >
          {{ item.meta?.title ?? item.name }}
        </RouterLink>
      </nav>
      <div class="account">
        <span>{{ authStore.user?.display_name ?? authStore.user?.username }}</span>
        <small>{{ authStore.roles.join(' / ') }}</small>
        <ElButton text @click="logout">退出</ElButton>
      </div>
    </header>
    <main class="app-content"><slot /></main>
  </div>
</template>

<style scoped lang="scss">
.app-shell {
  min-height: 100vh;
  background: #f4f7fb;
}
.app-header {
  position: sticky;
  top: 0;
  z-index: 10;
  min-height: 72px;
  display: flex;
  align-items: center;
  gap: 28px;
  padding: 0 32px;
  border-bottom: 1px solid #e4e9f1;
  background: rgb(255 255 255 / 94%);
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #172033;
  text-decoration: none;
}
.brand__mark {
  width: 38px;
  height: 38px;
  display: grid;
  place-items: center;
  border-radius: 12px;
  color: white;
  background: #2667ff;
  font-weight: 800;
}
.brand strong,
.brand small,
.account span,
.account small {
  display: block;
}
.brand small,
.account small {
  color: #8792a6;
  font-size: 12px;
}
.nav {
  flex: 1;
  display: flex;
  gap: 6px;
}
.nav a {
  padding: 25px 14px 21px;
  border-bottom: 3px solid transparent;
  color: #5f6b7d;
  text-decoration: none;
  font-weight: 600;
}
.nav a.active,
.nav a:hover {
  color: #2667ff;
  border-bottom-color: #2667ff;
}
.account {
  display: flex;
  align-items: center;
  gap: 10px;
}
.app-content {
  width: min(1180px, calc(100% - 40px));
  margin: auto;
  padding: 32px 0 56px;
}
@media (max-width: 760px) {
  .app-header {
    flex-wrap: wrap;
    padding: 12px 16px;
  }
  .nav {
    order: 3;
    width: 100%;
    overflow-x: auto;
  }
}
</style>
