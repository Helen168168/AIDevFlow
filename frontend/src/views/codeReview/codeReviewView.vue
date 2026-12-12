<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  dispatchCodeReviewTask,
  getCodeReviewTasks,
  retryCodeReviewTask,
  type CodeReviewTask,
} from '@/api/codeReview'
import AppShell from '@/components/appShell/AppShell.vue'
import CommonTable from '@/components/commonTable/CommonTable.vue'
import type { CommonTableColumn } from '@/components/commonTable/types'

defineOptions({ name: 'CodeReviewView' })
const router = useRouter()
const loading = ref(false)
const dispatchingTaskId = ref<string | null>(null)
const dispatchedTaskIds = ref<Set<string>>(new Set())
const tasks = ref<CodeReviewTask[]>([])
const pagination = reactive({ currentPage: 1, pageSize: 20, total: 0 })
let pollingTimer: ReturnType<typeof globalThis.setTimeout> | null = null
const columns: CommonTableColumn<CodeReviewTask>[] = [
  { prop: 'repository', label: '仓库', minWidth: 190 },
  { prop: 'pull_request_number', label: 'PR 编号', width: 100, align: 'center' },
  { prop: 'commit_message', label: '提交信息', minWidth: 260, showOverflowTooltip: true },
  { prop: 'commit_sha', label: '提交 SHA', minWidth: 150, slot: 'commitSha' },
  { prop: 'status', label: '状态', width: 110, align: 'center', slot: 'status' },
  { label: '分析进度', width: 190, align: 'center', slot: 'progress' },
  { prop: 'ci_results', label: 'CI 检查', width: 100, align: 'center', slot: 'ciResults' },
  { prop: 'created_time', label: '创建时间', minWidth: 180 },
  { label: '操作', width: 250, align: 'center', slot: 'actions' },
]
const labels: Record<string, string> = {
  pending: '等待中',
  running: '审查中',
  succeeded: '已完成',
  failed: '失败',
}
const progressLabels: Record<string, string> = {
  pending: '等待 Worker 领取',
  running: 'Agent 分析中',
  succeeded: '分析完成',
  failed: '分析失败',
}
function statusLabel(status: string): string {
  return labels[status] ?? status
}
function statusType(status: string): 'success' | 'warning' | 'danger' | 'info' {
  if (status === 'succeeded') {
    return 'success'
  }
  if (status === 'pending' || status === 'running') {
    return 'warning'
  }
  return status === 'failed' ? 'danger' : 'info'
}
function progressPercentage(status: string): number {
  if (status === 'pending') {
    return 15
  }
  return status === 'running' ? 60 : 100
}
function progressStatus(status: string): 'success' | 'exception' | undefined {
  if (status === 'succeeded') {
    return 'success'
  }
  return status === 'failed' ? 'exception' : undefined
}
async function loadTasks(): Promise<void> {
  loading.value = true
  try {
    const data = await getCodeReviewTasks(pagination.currentPage, pagination.pageSize)
    tasks.value = data.items
    pagination.total = data.total
    schedulePolling()
  } finally {
    loading.value = false
  }
}
function schedulePolling(): void {
  if (pollingTimer) {
    globalThis.clearTimeout(pollingTimer)
  }
  pollingTimer = null
  dispatchedTaskIds.value = new Set(
    [...dispatchedTaskIds.value].filter((taskId) => {
      const task = tasks.value.find((item) => item.task_id === taskId)
      return task?.status === 'pending' || task?.status === 'running'
    }),
  )
  const active = tasks.value.some(
    (task) =>
      task.status === 'running' ||
      (task.status === 'pending' && dispatchedTaskIds.value.has(task.task_id)),
  )
  if (active) {
    pollingTimer = globalThis.setTimeout(() => {
      pollingTimer = null
      void loadTasks()
    }, 3000)
  }
}
function openDetail(task: CodeReviewTask): void {
  void router.push({ name: 'code-review-detail', params: { taskId: task.task_id } })
}
function canDispatch(task: CodeReviewTask): boolean {
  return task.status === 'pending' || task.status === 'failed'
}
async function triggerAnalysis(task: CodeReviewTask): Promise<void> {
  if (!canDispatch(task) || dispatchingTaskId.value) {
    return
  }
  dispatchingTaskId.value = task.task_id
  try {
    await (task.status === 'failed' ? retryCodeReviewTask : dispatchCodeReviewTask)(task.task_id)
    dispatchedTaskIds.value = new Set(dispatchedTaskIds.value).add(task.task_id)
    ElMessage.success('Worker Agent 分析任务已触发')
    await loadTasks()
  } finally {
    dispatchingTaskId.value = null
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
onBeforeUnmount(() => {
  if (pollingTimer) {
    globalThis.clearTimeout(pollingTimer)
  }
})
</script>

<template>
  <AppShell>
    <section class="heading">
      <div>
        <p>CODE REVIEW</p>
        <h1>代码审查</h1>
        <span>查看由 GitHub Actions 提交的 PR 代码审查任务。</span>
      </div>
      <ElButton :loading="loading" @click="loadTasks">刷新</ElButton>
    </section>
    <section class="panel">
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
        <template #commitSha="{ row }"
          ><code class="sha" :title="String(row.commit_sha)">{{
            String(row.commit_sha).slice(0, 12)
          }}</code></template
        >
        <template #status="{ row }"
          ><ElTag :type="statusType(String(row.status))">{{
            statusLabel(String(row.status))
          }}</ElTag></template
        >
        <template #progress="{ row }"
          ><div class="progress-cell">
            <ElProgress
              :percentage="progressPercentage(String(row.status))"
              :status="progressStatus(String(row.status))"
              :indeterminate="String(row.status) === 'running'"
              :duration="2"
              :show-text="false"
            /><span>{{ progressLabels[String(row.status)] ?? row.status }}</span>
          </div></template
        >
        <template #ciResults="{ row }">{{
          Array.isArray(row.ci_results) ? row.ci_results.length : 0
        }}</template>
        <template #actions="{ row }"
          ><ElButton link type="primary" @click.stop="openDetail(row as CodeReviewTask)"
            >查看详情</ElButton
          ><ElButton
            v-if="canDispatch(row as CodeReviewTask)"
            link
            type="success"
            :loading="dispatchingTaskId === String(row.task_id)"
            :disabled="dispatchedTaskIds.has(String(row.task_id))"
            @click.stop="triggerAnalysis(row as CodeReviewTask)"
            >{{
              dispatchedTaskIds.has(String(row.task_id))
                ? '已触发'
                : String(row.status) === 'failed'
                  ? '重新触发分析'
                  : '触发 Agent 分析'
            }}</ElButton
          ></template
        >
      </CommonTable>
    </section>
  </AppShell>
</template>

<style scoped lang="scss">
.heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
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
  color: #172033;
  font-size: 32px;
}
.heading span,
.progress-cell span {
  color: #7b879a;
}
.panel {
  padding: 22px;
  border: 1px solid #e3e9f2;
  border-radius: 16px;
  background: #fff;
}
.sha {
  color: #2667ff;
}
.progress-cell {
  display: grid;
  gap: 6px;
  text-align: left;
}
.progress-cell span {
  font-size: 12px;
}
@media (max-width: 820px) {
  .heading {
    align-items: flex-start;
    flex-direction: column;
  }
  .panel {
    overflow-x: auto;
    padding: 14px;
  }
}
</style>
