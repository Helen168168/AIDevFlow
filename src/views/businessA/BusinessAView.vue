<script setup lang="ts">
import { reactive } from 'vue'
import { useRouter } from 'vue-router'

import {
  CommonTable,
  type CommonTableColumn,
  type CommonTablePagination,
  type CommonTableRow,
} from '@/components/commonTable'
import { useAuthStore } from '@/stores/auth'
import { usePermissionStore } from '@/stores/permission'

defineOptions({ name: 'BusinessAView' })

const router = useRouter()
const authStore = useAuthStore()
const permissionStore = usePermissionStore()

const columns: CommonTableColumn[] = [
  { type: 'selection', width: 48 },
  { prop: 'title', label: '内容标题', minWidth: 220 },
  { prop: 'platform', label: '发布平台', width: 120 },
  { prop: 'status', label: '状态', width: 100, slot: 'status' },
  { prop: 'updatedAt', label: '更新时间', width: 180, sortable: 'custom' },
  { label: '操作', width: 120, align: 'center', slot: 'actions', fixed: 'right' },
]

const tableData: CommonTableRow[] = [
  {
    id: 1,
    title: 'AI 工具提升内容生产效率',
    platform: '微信公众号',
    status: '已发布',
    updatedAt: '2026-12-05 10:30',
  },
  {
    id: 2,
    title: '一人公司内容增长实践',
    platform: '小红书',
    status: '草稿',
    updatedAt: '2026-12-04 18:20',
  },
  {
    id: 3,
    title: '垂直 SaaS 机会观察',
    platform: '知识星球',
    status: '审核中',
    updatedAt: '2026-12-03 14:15',
  },
]

const pagination = reactive<CommonTablePagination>({
  currentPage: 1,
  pageSize: 10,
  total: tableData.length,
})

/** 清理权限路由和登录状态，然后使用 Vue Router 返回登录页。 */
async function logout(): Promise<void> {
  permissionStore.resetRoutes()
  authStore.logout()
  await router.replace('/login')
}
</script>

<template>
  <main class="business-a-view">
    <header class="business-a-view__header">
      <section>
        <p>AI CONTENT GROWTH</p>
        <h1>内容增长工作台</h1>
        <span>登录、动态路由与公共表格组件已就绪。</span>
      </section>
      <ElButton @click="logout">退出登录</ElButton>
    </header>

    <section class="business-a-view__content">
      <CommonTable
        :data="tableData"
        :columns="columns"
        :pagination="pagination"
        @page-change="pagination.currentPage = $event"
        @page-size-change="pagination.pageSize = $event"
      >
        <template #header>
          <div class="table-heading">
            <div>
              <h2>内容列表</h2>
              <span>通过列配置渲染，特殊内容使用插槽扩展。</span>
            </div>
            <ElButton type="primary">新建内容</ElButton>
          </div>
        </template>
        <template #status="{ value }">
          <ElTag :type="value === '已发布' ? 'success' : value === '审核中' ? 'warning' : 'info'">
            {{ value }}
          </ElTag>
        </template>
        <template #actions="{ row }">
          <ElButton link type="primary">编辑 {{ row.id }}</ElButton>
        </template>
      </CommonTable>
    </section>
  </main>
</template>

<style scoped lang="scss">
.business-a-view {
  min-height: 100vh;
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

  &__header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
  }

  &__content {
    margin-top: 32px;
    padding: 24px;
    border-radius: 12px;
    background: #fff;
    box-shadow: 0 8px 30px rgb(15 23 42 / 6%);
  }
}

.table-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;

  h2 {
    margin: 0 0 6px;
    font-size: 20px;
  }
}
</style>
