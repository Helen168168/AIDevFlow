<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'

import { getCodeReviewTasks, type CodeReviewTask } from '@/api/codeReview'
import AppShell from '@/components/appShell/AppShell.vue'
import CommonTable from '@/components/commonTable/CommonTable.vue'
import type { CommonTableColumn } from '@/components/commonTable/types'

defineOptions({ name: 'CodeReviewView' })

const loading = ref(false)
const tasks = ref<CodeReviewTask[]>([])
const pagination = reactive({
  currentPage: 1,
  pageSize: 20,
  total: 0,
})
const columns: CommonTableColumn<CodeReviewTask>[] = [
  { prop: 'repository', label: '仓库', minWidth: 190 },
  { prop: 'pull_request_number', label: 'PR 编号', width: 100, align: 'center' },
  {
    prop: 'commit_message',
    label: '提交信息',
    minWidth: 280,
    showOverflowTooltip: true,
  },
  { prop: 'commit_sha', label: '提交 SHA', minWidth: 190, slot: 'commitSha' },
  { prop: 'status', label: '状态', width: 110, align: 'center', slot: 'status' },
  { prop: 'ci_results', label: 'CI 检查', width: 100, align: 'center', slot: 'ciResults' },
  { prop: 'created_time', label: '创建时间', minWidth: 180 },
]

async function loadTasks(): Promise<void> {
  loading.value = true
  try {
    const pageData = await getCodeReviewTasks(pagination.currentPage, pagination.pageSize)
    tasks.value = pageData.items
    pagination.total = pageData.total
  } finally {
    loading.value = false
  }
}

function changePage(page: number): void {
  pagination.currentPage = page
  void loadTasks()
}

function changePageSize(size: number): void {
  pagination.pageSize = size
  pagination.currentPage = 1
  void loadTasks()
}

onMounted(loadTasks)
</script>

<template>
  <AppShell>
    <section class="code-review__heading">
      <div>
        <p>CODE REVIEW</p>
        <h1>代码审查</h1>
        <span>查看由 GitHub Actions 提交的 PR 代码审查任务。</span>
      </div>
      <ElButton :loading="loading" @click="loadTasks">刷新</ElButton>
    </section>

    <section class="code-review__panel">
      <CommonTable
        :data="tasks"
        :columns="columns"
        :loading="loading"
        :pagination="pagination"
        row-key="task_id"
        border
        @page-change="changePage"
        @page-size-change="changePageSize"
      >
        <template #commitSha="{ row }">
          <code class="code-review__sha" :title="String(row.commit_sha)">{{
            String(row.commit_sha).slice(0, 12)
          }}</code>
        </template>
        <template #status="{ row }">
          <ElTag :type="row.status === 'pending' ? 'warning' : 'success'" effect="light">
            {{ row.status }}
          </ElTag>
        </template>
        <template #ciResults="{ row }">
          {{ Array.isArray(row.ci_results) ? row.ci_results.length : 0 }}
        </template>
      </CommonTable>
    </section>
  </AppShell>
</template>

<style scoped lang="scss">
.code-review__heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 22px;
}
.code-review__heading p {
  margin: 0;
  color: #2667ff;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.14em;
}
.code-review__heading h1 {
  margin: 8px 0;
  color: #172033;
  font-size: 32px;
}
.code-review__heading span {
  color: #7b879a;
}
.code-review__panel {
  padding: 22px;
  border: 1px solid #e3e9f2;
  border-radius: 16px;
  background: white;
}
.code-review__sha {
  color: #2667ff;
  font-family: 'SFMono-Regular', Consolas, monospace;
}
@media (max-width: 820px) {
  .code-review__heading {
    align-items: flex-start;
    flex-direction: column;
  }
  .code-review__panel {
    overflow-x: auto;
    padding: 14px;
  }
}
</style>
