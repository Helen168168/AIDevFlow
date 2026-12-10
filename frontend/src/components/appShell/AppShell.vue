<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'
import { usePermissionStore } from '@/stores/permission'

defineOptions({ name: 'AppShell' })

withDefaults(defineProps<{ fullBleed?: boolean }>(), {
  fullBleed: false,
})

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const permissionStore = usePermissionStore()
const menuItems = computed(() => {
  const items = [
    { path: '/', title: '前端架构', name: 'home' },
    { path: '/backend-architecture', title: '后端架构图', name: 'backend-architecture' },
  ]
  if (!authStore.isAuthenticated) {
    return items
  }

  items.push({ path: '/token-analysis', title: 'Token 分析中心', name: 'token-analysis' })
  items.push({ path: '/code-review', title: '代码审查', name: 'code-review' })
  permissionStore.accessRoutes
    .filter(
      (item) =>
        !item.meta?.hidden &&
        item.path !== '/token-analysis' &&
        item.path !== '/code-review' &&
        item.path !== '/dashboard',
    )
    .forEach((item) => {
      items.push({
        path: item.path,
        title: String(item.meta?.title ?? item.name ?? item.path),
        name: String(item.name ?? item.path),
      })
    })
  return items
})

async function logout(): Promise<void> {
  permissionStore.resetRoutes()
  authStore.logout()
  await router.replace('/login')
}
</script>

<template>
  <div class="app-shell">
    <aside class="app-sidebar">
      <RouterLink class="brand" to="/">
        <span class="brand__mark">AI</span>
        <span><strong>AI + 人协同框架</strong><small>权限验证环境</small></span>
      </RouterLink>
      <nav class="nav">
        <RouterLink
          v-for="item in menuItems"
          :key="String(item.name)"
          :to="item.path"
          :class="{
            active:
              route.path === item.path ||
              (item.path === '/' && route.path === '/architectures') ||
              (item.path === '/code-review' && route.path.startsWith('/code-review/')),
          }"
        >
          {{ item.title }}
        </RouterLink>
      </nav>
      <div v-if="authStore.isAuthenticated" class="account">
        <span>{{ authStore.user?.display_name ?? authStore.user?.username }}</span>
        <small>{{ authStore.roles.join(' / ') }}</small>
        <ElButton text @click="logout">退出</ElButton>
      </div>
    </aside>
    <main class="app-content" :class="{ 'app-content--full': fullBleed }"><slot /></main>
  </div>
</template>

<style scoped lang="scss">
.app-shell {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 236px minmax(0, 1fr);
  background: #f4f7fb;
}
.app-sidebar {
  position: sticky;
  top: 0;
  z-index: 10;
  height: 100vh;
  display: flex;
  flex-direction: column;
  padding: 24px 18px;
  border-right: 1px solid #e4e9f1;
  background: rgb(255 255 255 / 96%);
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #172033;
  text-decoration: none;
  padding: 4px;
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
  margin-top: 28px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.nav a {
  padding: 13px 14px;
  border-left: 3px solid transparent;
  border-radius: 8px;
  color: #5f6b7d;
  text-decoration: none;
  font-weight: 600;
}
.nav a.active,
.nav a:hover {
  color: #2667ff;
  border-left-color: #2667ff;
  background: #eff4ff;
}
.account {
  margin-top: auto;
  padding: 14px 10px;
  border-top: 1px solid #edf0f5;
}
.app-content {
  width: 100%;
  min-width: 0;
  padding: 32px 32px 56px;
}
.app-content--full {
  padding: 0;
}
@media (max-width: 820px) {
  .app-shell {
    display: block;
  }
  .app-sidebar {
    position: sticky;
    height: auto;
    min-height: 72px;
    flex-direction: row;
    align-items: center;
    gap: 12px;
    padding: 12px 16px;
    border-right: 0;
    border-bottom: 1px solid #e4e9f1;
  }
  .brand small,
  .account {
    display: none;
  }
  .nav {
    margin: 0 0 0 auto;
    flex-direction: row;
    width: 100%;
    overflow-x: auto;
  }
  .nav a {
    white-space: nowrap;
  }
  .app-content {
    width: 100%;
    padding-top: 20px;
  }
  .app-content--full {
    padding: 0;
  }
}
</style>
