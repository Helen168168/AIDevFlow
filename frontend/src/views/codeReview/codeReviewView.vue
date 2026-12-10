<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import {
  dispatchCodeReviewTask,
  getCodeReviewTaskDetail,
  getCodeReviewTasks,
  retryCodeReviewTask,
  type CodeReviewTask,
  type CodeReviewTaskDetail,
} from '@/api/codeReview'
import AppShell from '@/components/appShell/AppShell.vue'
import CommonTable from '@/components/commonTable/CommonTable.vue'
import type { CommonTableColumn } from '@/components/commonTable/types'

defineOptions({ name: 'CodeReviewView' })
const loading = ref(false)
const detailLoading = ref(false)
const detailVisible = ref(false)
const dispatchingTaskId = ref<string | null>(null)
const dispatchedTaskIds = ref<Set<string>>(new Set())
const tasks = ref<CodeReviewTask[]>([])
const detail = ref<CodeReviewTaskDetail | null>(null)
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
const latestAttempt = computed(() => detail.value?.attempts.at(-1) ?? null)
const toolCalls = computed(() => latestAttempt.value?.tool_calls ?? [])
const prUrl = computed(() =>
  detail.value
    ? `https://github.com/${detail.value.repository}/pull/${detail.value.pull_request_number}`
    : '#',
)
const statusLabels: Record<string, string> = {
  pending: '等待中',
  running: '审查中',
  succeeded: '已完成',
  failed: '失败',
}
function statusLabel(status: string): string {
  return statusLabels[status] ?? status
}
function statusType(status: string): 'success' | 'warning' | 'danger' | 'info' {
  if (status === 'succeeded') {
    return 'success'
  }
  if (status === 'pending' || status === 'running') {
    return 'warning'
  }
  if (status === 'failed') {
    return 'danger'
  }
  return 'info'
}
function progressPercentage(status: string): number {
  if (status === 'pending') {
    return 15
  }
  if (status === 'running') {
    return 60
  }
  return 100
}
function progressStatus(status: string): 'success' | 'exception' | undefined {
  if (status === 'succeeded') {
    return 'success'
  }
  if (status === 'failed') {
    return 'exception'
  }
  return undefined
}
function progressText(status: string): string {
  const labels: Record<string, string> = {
    pending: '等待 Worker 领取',
    running: 'Agent 分析中',
    succeeded: '分析完成',
    failed: '分析失败',
  }
  return labels[status] ?? status
}
function formatDuration(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return '—'
  }
  return value < 1000 ? `${value} ms` : `${(value / 1000).toFixed(2)} s`
}
function formatTokens(value: number | null | undefined): string {
  return value === null || value === undefined ? '—' : value.toLocaleString('zh-CN')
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
    pollingTimer = null
  }
  dispatchedTaskIds.value = new Set(
    [...dispatchedTaskIds.value].filter((taskId) => {
      const task = tasks.value.find((item) => item.task_id === taskId)
      return task?.status === 'pending' || task?.status === 'running'
    }),
  )
  const hasActiveTask = tasks.value.some(
    (task) =>
      task.status === 'running' ||
      (task.status === 'pending' && dispatchedTaskIds.value.has(task.task_id)),
  )
  if (!hasActiveTask) {
    return
  }
  pollingTimer = globalThis.setTimeout(() => {
    pollingTimer = null
    void loadTasks()
  }, 3000)
}
async function openDetail(task: CodeReviewTask): Promise<void> {
  detailVisible.value = true
  detailLoading.value = true
  detail.value = null
  try {
    detail.value = await getCodeReviewTaskDetail(task.task_id)
  } finally {
    detailLoading.value = false
  }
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
    const action = task.status === 'failed' ? retryCodeReviewTask : dispatchCodeReviewTask
    await action(task.task_id)
    dispatchedTaskIds.value = new Set(dispatchedTaskIds.value).add(task.task_id)
    ElMessage.success('Worker Agent 分析任务已触发')
    await loadTasks()
    if (detail.value?.task_id === task.task_id) {
      detail.value = await getCodeReviewTaskDetail(task.task_id)
    }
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
        <template #progress="{ row }">
          <div class="progress-cell">
            <ElProgress
              :percentage="progressPercentage(String(row.status))"
              :status="progressStatus(String(row.status))"
              :indeterminate="String(row.status) === 'running'"
              :duration="2"
              :show-text="false"
            />
            <span>{{ progressText(String(row.status)) }}</span>
          </div>
        </template>
        <template #ciResults="{ row }">{{
          Array.isArray(row.ci_results) ? row.ci_results.length : 0
        }}</template>
        <template #actions="{ row }">
          <ElButton link type="primary" @click.stop="openDetail(row as CodeReviewTask)">
            查看详情
          </ElButton>
          <ElButton
            v-if="canDispatch(row as CodeReviewTask)"
            link
            type="success"
            :loading="dispatchingTaskId === String(row.task_id)"
            :disabled="dispatchedTaskIds.has(String(row.task_id))"
            @click.stop="triggerAnalysis(row as CodeReviewTask)"
          >
            {{
              dispatchedTaskIds.has(String(row.task_id))
                ? '已触发'
                : String(row.status) === 'failed'
                  ? '重新触发分析'
                  : '触发 Agent 分析'
            }}
          </ElButton>
        </template>
      </CommonTable>
    </section>

    <ElDrawer v-model="detailVisible" title="代码审查详情" size="min(760px, 92vw)">
      <div v-loading="detailLoading" class="detail">
        <template v-if="detail">
          <header class="detail-top">
            <div>
              <strong>{{ detail.repository }} #{{ detail.pull_request_number }}</strong>
              <p>{{ detail.commit_message }}</p>
            </div>
            <div class="links">
              <ElLink :href="prUrl" target="_blank" type="primary">查看 PR ↗</ElLink
              ><code :title="detail.commit_sha">{{ detail.commit_sha.slice(0, 8) }}</code>
            </div>
          </header>

          <section class="card">
            <div class="title">
              <h2>审查结果</h2>
              <ElTag :type="statusType(detail.status)">{{ statusLabel(detail.status) }}</ElTag>
            </div>
            <ElAlert
              v-if="detail.failure_reason"
              :title="detail.failure_reason"
              type="error"
              :closable="false"
              show-icon
            />
            <div v-if="detail.report?.suggestions.length" class="suggestions">
              <article
                v-for="(item, index) in detail.report.suggestions"
                :key="`${item.code_location}-${index}`"
                class="suggestion"
              >
                <div class="title">
                  <code>{{ item.code_location }}</code><ElTag
                    :type="item.conclusion === 'supported' ? 'danger' : 'warning'"
                    size="small"
                    effect="plain"
                    >{{ item.conclusion === 'supported' ? '依据充分' : '需人工验证' }}</ElTag
                  >
                </div>
                <dl>
                  <dt>问题</dt>
                  <dd>{{ item.problem_and_impact }}</dd>
                  <dt>依据</dt>
                  <dd>{{ item.evidence }}</dd>
                  <dt>验证或修改建议</dt>
                  <dd>{{ item.recommendation }}</dd>
                </dl>
              </article>
            </div>
            <ElEmpty
              v-else-if="detail.status === 'succeeded'"
              description="本次审查未发现有足够依据的问题"
              :image-size="72"
            />
            <p v-else class="muted">审查尚未完成，暂无结果。</p>
          </section>

          <section v-if="detail.report" class="card">
            <h2>审查覆盖范围</h2>
            <div class="coverage">
              <div>
                <strong>已审查（{{ detail.report.reviewed_files?.length ?? 0 }}）</strong>
                <ul v-if="detail.report.reviewed_files?.length">
                  <li v-for="item in detail.report.reviewed_files" :key="item.path">
                    <code>{{ item.path }}</code>
                  </li>
                </ul>
                <span v-else>无</span>
              </div>
              <div>
                <strong>已跳过（{{ detail.report.skipped_files?.length ?? 0 }}）</strong>
                <ul v-if="detail.report.skipped_files?.length">
                  <li
                    v-for="item in detail.report.skipped_files"
                    :key="`${item.path}-${item.reason}`"
                  >
                    <code>{{ item.path }}</code><span>{{ item.reason }}</span>
                  </li>
                </ul>
                <span v-else>无</span>
              </div>
              <div>
                <strong>未审查（{{ detail.report.unreviewed_files?.length ?? 0 }}）</strong>
                <ul v-if="detail.report.unreviewed_files?.length">
                  <li
                    v-for="item in detail.report.unreviewed_files"
                    :key="`${item.path}-${item.reason}`"
                  >
                    <code>{{ item.path }}</code><span>{{ item.reason }}</span>
                  </li>
                </ul>
                <span v-else>无</span>
              </div>
            </div>
          </section>

          <section class="card">
            <h2>工具调用</h2>
            <ElCollapse v-if="toolCalls.length">
              <ElCollapseItem
                v-for="(call, index) in toolCalls"
                :key="index"
                :name="index"
                :title="`${call.tool ?? '未知工具'} · ${call.query ?? '无查询参数'}`"
              >
                <div class="tool">
                  <p><b>状态：</b>{{ call.succeeded === false ? '失败' : '成功' }}</p>
                  <p><b>耗时：</b>{{ formatDuration(call.duration_ms) }}</p>
                  <div>
                    <b>引用规范：</b>
                    <ul v-if="call.matched_paths?.length">
                      <li v-for="path in call.matched_paths" :key="path">
                        <code>{{ path }}</code>
                      </li>
                    </ul>
                    <span v-else>未引用规范文件</span>
                  </div>
                  <details v-if="call.result">
                    <summary>查看工具返回记录</summary>
                    <pre>{{ call.result }}</pre>
                  </details>
                </div>
              </ElCollapseItem>
            </ElCollapse>
            <p v-else class="muted">本次运行未调用工具。</p>
          </section>

          <section class="card">
            <h2>运行信息</h2>
            <div class="run-info">
              <div>
                <span>模型</span><strong>{{ latestAttempt?.model ?? '—' }}</strong>
              </div>
              <div>
                <span>总耗时</span><strong>{{ formatDuration(detail.duration_ms) }}</strong>
              </div>
              <div>
                <span>输入 Token</span
                ><strong>{{ formatTokens(detail.usage.input_tokens) }}</strong>
              </div>
              <div>
                <span>输出 Token</span
                ><strong>{{ formatTokens(detail.usage.output_tokens) }}</strong>
              </div>
            </div>
          </section>
        </template>
      </div>
    </ElDrawer>
  </AppShell>
</template>

<style scoped lang="scss">
.heading,
.detail-top,
.title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.heading {
  align-items: flex-end;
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
.detail-top p,
.muted {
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
  color: #7b879a;
  font-size: 12px;
}
.detail {
  min-height: 240px;
  // ElDrawer is teleported outside AppShell, so it otherwise inherits the
  // light text color from :root instead of the page's dark content color.
  color: #172033;
}
.detail-top {
  align-items: flex-start;
  padding-bottom: 20px;
}
.detail-top strong {
  font-size: 18px;
}
.detail-top p {
  margin: 6px 0 0;
}
.links {
  display: flex;
  align-items: center;
  gap: 12px;
  white-space: nowrap;
}
.links code,
.suggestion > .title code {
  padding: 4px 8px;
  border-radius: 6px;
  background: #eef4ff;
  color: #2667ff;
}
.card {
  margin-bottom: 16px;
  padding: 20px;
  border: 1px solid #e3e9f2;
  border-radius: 12px;
}
.card h2 {
  margin: 0 0 16px;
  font-size: 17px;
}
.suggestions {
  display: grid;
  gap: 14px;
}
.suggestion {
  padding: 16px;
  border-left: 3px solid #f56c6c;
  border-radius: 8px;
  background: #fafbfc;
}
.suggestion dl {
  display: grid;
  grid-template-columns: 110px 1fr;
  gap: 10px 14px;
  margin: 16px 0 0;
}
.suggestion dt {
  color: #7b879a;
  font-weight: 600;
}
.suggestion dd {
  margin: 0;
  line-height: 1.65;
  white-space: pre-wrap;
}
.coverage {
  display: grid;
  gap: 14px;
}
.coverage > div {
  padding: 14px;
  border-radius: 8px;
  background: #f6f8fb;
}
.coverage ul {
  display: grid;
  gap: 7px;
  margin: 10px 0 0;
  padding-left: 20px;
}
.coverage li span {
  margin-left: 10px;
  color: #7b879a;
}
.tool p {
  margin: 0 0 10px;
}
.tool ul {
  margin: 8px 0;
  padding-left: 20px;
}
.tool details {
  margin-top: 14px;
}
.tool pre {
  max-height: 240px;
  overflow: auto;
  padding: 12px;
  border-radius: 8px;
  background: #172033;
  color: #dce6f7;
  white-space: pre-wrap;
}
.run-info {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}
.run-info > div {
  padding: 14px;
  border-radius: 9px;
  background: #f6f8fb;
}
.run-info span,
.run-info strong {
  display: block;
}
.run-info span {
  margin-bottom: 7px;
  color: #7b879a;
  font-size: 12px;
}
@media (max-width: 820px) {
  .heading,
  .detail-top,
  .suggestion > .title {
    align-items: flex-start;
    flex-direction: column;
  }
  .panel {
    overflow-x: auto;
    padding: 14px;
  }
  .suggestion dl,
  .run-info {
    grid-template-columns: 1fr;
  }
}
</style>
