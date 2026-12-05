<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { getRouteRoleConfigs, saveRouteRoleConfigs } from '@/api/routeConfig'
import AppShell from '@/components/appShell/appShell.vue'
import { usePermissionStore } from '@/stores/permission'
import type { RouteRoleConfig } from '@/types/demo'

defineOptions({ name: 'RouteConfigView' })
const router = useRouter()
const permissionStore = usePermissionStore()
const loading = ref(false)
const saving = ref(false)
const configs = ref<RouteRoleConfig[]>([])
const roles = [
  { value: 'admin', label: '管理员' },
  { value: 'operator', label: '运营' },
  { value: 'viewer', label: '访客' },
]

async function loadData(): Promise<void> {
  loading.value = true
  try {
    configs.value = await getRouteRoleConfigs()
  } finally {
    loading.value = false
  }
}
async function save(): Promise<void> {
  saving.value = true
  try {
    configs.value = await saveRouteRoleConfigs(configs.value)
    ElMessage.success('配置已保存')
    permissionStore.resetRoutes()
    await router.replace('/')
  } finally {
    saving.value = false
  }
}
onMounted(loadData)
</script>

<template>
  <AppShell>
    <section class="heading">
      <div>
        <p>ROUTE ACCESS</p>
        <h1>动态路由配置</h1>
        <span>设置角色可访问页面，保存后立即重载路由。</span>
      </div>
      <ElButton type="primary" :loading="saving" @click="save">保存并刷新路由</ElButton>
    </section>
    <section v-loading="loading" class="config-list">
      <article v-for="item in configs" :key="item.key" class="config-card">
        <div>
          <h2>{{ item.title }}</h2>
          <code>{{ item.path }}</code
          ><small>{{ item.component }}</small>
        </div>
        <ElCheckboxGroup v-model="item.roles"
          ><ElCheckbox v-for="role in roles" :key="role.value" :value="role.value">{{
            role.label
          }}</ElCheckbox></ElCheckboxGroup
        >
      </article>
    </section>
    <ElAlert
      title="取消管理员的路由配置权限后，本页面会从菜单消失；重启开发服务可恢复默认配置。"
      type="info"
      show-icon
      :closable="false"
    />
  </AppShell>
</template>

<style scoped lang="scss">
.heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 22px;
}
.heading p {
  margin: 0;
  color: #2667ff;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.14em;
}
.heading h1 {
  margin: 8px 0;
  font-size: 32px;
}
.heading span {
  color: #7b879a;
}
.config-list {
  display: grid;
  gap: 14px;
  margin-bottom: 20px;
}
.config-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 30px;
  padding: 22px;
  border: 1px solid #e3e9f2;
  border-radius: 16px;
  background: white;
}
.config-card h2 {
  margin: 0 0 7px;
  font-size: 18px;
}
.config-card code,
.config-card small {
  display: block;
}
.config-card code {
  color: #2667ff;
}
.config-card small {
  margin-top: 5px;
  color: #929caf;
}
</style>
