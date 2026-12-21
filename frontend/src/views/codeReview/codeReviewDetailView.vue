<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  getCodeReviewTaskDetail,
  retryCodeReviewTask,
  type CodeReviewBatchExecution,
  type CodeReviewDimension,
  type CodeReviewSuggestion,
  type CodeReviewTaskDetail,
} from '@/api/codeReview'
import AppShell from '@/components/appShell/AppShell.vue'
import { buildFileReviewResults, hasIncompleteReview } from './codeReviewDetail'

defineOptions({ name: 'CodeReviewDetailView' })
const route = useRoute()
const router = useRouter()
const loading = ref(false)
const retrying = ref(false)
const printing = ref(false)
const detail = ref<CodeReviewTaskDetail | null>(null)
const activeDimension = ref<'all' | CodeReviewDimension>('all')
const levelFilter = ref('all')
const conclusionFilter = ref('all')
const pathFilter = ref('')
let pollingTimer: ReturnType<typeof globalThis.setTimeout> | null = null

const dimensionConfigs: Array<{ key: CodeReviewDimension; label: string; icon: string }> = [
  { key: 'frontend_code', label: '前端代码规范', icon: '▣' },
  { key: 'backend_code', label: '后端代码规范', icon: '⌘' },
  { key: 'frontend_security', label: '前端安全规范', icon: '◇' },
  { key: 'backend_security', label: '后端安全规范', icon: '⬡' },
]
const dimensionLabel = Object.fromEntries(dimensionConfigs.map((item) => [item.key, item.label]))
const latestAttempt = computed(() => detail.value?.attempts?.at(-1) ?? null)
const batches = computed(() => latestAttempt.value?.batch_executions ?? [])
const suggestions = computed(() => detail.value?.report?.suggestions ?? [])
const incomplete = computed(() => hasIncompleteReview(detail.value?.report, batches.value))
const sourceBranch = computed(() => {
  const message = detail.value?.commit_message ?? ''
  return message.match(/提交分支：(.+?) ·/)?.[1] ?? '—'
})
const displayedCommitMessage = computed(() =>
  (detail.value?.commit_message ?? '').replace(/ · 提交分支：.+? · /, ' · '),
)

function fallbackDimension(item: CodeReviewSuggestion): CodeReviewDimension {
  return item.code_location.toLowerCase().startsWith('frontend/') ? 'frontend_code' : 'backend_code'
}
function issueDimension(item: CodeReviewSuggestion): CodeReviewDimension {
  return item.dimension ?? fallbackDimension(item)
}
function dimensionBatches(key: CodeReviewDimension): CodeReviewBatchExecution[] {
  const explicit = batches.value.filter((item) => item.dimension === key)
  if (explicit.length) {
    return explicit
  }
  if (batches.value.some((item) => item.dimension)) {
    return []
  }
  const side = key.startsWith('frontend') ? 'frontend' : 'backend'
  return key.endsWith('_code')
    ? batches.value.filter((item) => item.side === side || item.side === 'mixed')
    : []
}
function countIssues(
  key: CodeReviewDimension,
  predicate: (item: CodeReviewSuggestion) => boolean,
): number {
  return suggestions.value.filter((item) => issueDimension(item) === key && predicate(item)).length
}
const dimensions = computed(() =>
  dimensionConfigs.map((config) => {
    const items = dimensionBatches(config.key)
    const completed = items.filter((item) => item.status === 'completed').length
    const failed = items.some((item) => ['failed', 'skipped'].includes(item.status))
    const running = items.some((item) => ['running', 'not_started'].includes(item.status))
    let status = 'completed'
    if (!items.length) {
      status = 'not_applicable'
    } else if (failed && completed) {
      status = 'partial'
    } else if (failed) {
      status = 'failed'
    } else if (running) {
      status = 'running'
    }
    return {
      ...config,
      items,
      completed,
      status,
      duration: items.reduce((sum, item) => sum + (item.duration_ms ?? 0), 0),
      blocking: countIssues(config.key, (item) => item.handling_level === 'blocking'),
      advisory: countIssues(config.key, (item) => item.handling_level === 'advisory'),
      verification: countIssues(
        config.key,
        (item) => item.conclusion === 'needs_human_verification',
      ),
    }
  }),
)
const statusLabel: Record<string, string> = {
  pending: '等待中',
  running: '审查中',
  succeeded: '审查完成',
  failed: '审查失败',
  completed: '审查完成',
  partial: '部分完成',
  not_applicable: '无需审查',
  not_started: '未开始',
  skipped: '已跳过',
}
const filteredSuggestions = computed(() => {
  const dimension = printing.value ? 'all' : activeDimension.value
  const level = printing.value ? 'all' : levelFilter.value
  const conclusion = printing.value ? 'all' : conclusionFilter.value
  const query = printing.value ? '' : pathFilter.value.trim().toLowerCase()
  return [...suggestions.value]
    .filter((item) => dimension === 'all' || issueDimension(item) === dimension)
    .filter((item) => level === 'all' || item.handling_level === level)
    .filter((item) => conclusion === 'all' || item.conclusion === conclusion)
    .filter(
      (item) =>
        !query || `${item.code_location} ${item.problem_and_impact}`.toLowerCase().includes(query),
    )
    .sort((left, right) => issuePriority(left) - issuePriority(right))
})
function issuePriority(item: CodeReviewSuggestion): number {
  if (item.handling_level === 'blocking' && item.conclusion === 'supported') {
    return 0
  }
  return item.conclusion === 'needs_human_verification' ? 1 : 2
}
const allFiles = computed(() => buildFileReviewResults(detail.value?.report, batches.value))
const changedFileCount = computed(() => allFiles.value.length)
const reviewedFileCount = computed(
  () => allFiles.value.filter((item) => item.status === 'completed').length,
)
const coverage = computed(() =>
  changedFileCount.value ? Math.round((reviewedFileCount.value / changedFileCount.value) * 100) : 0,
)
const blockingCount = computed(
  () => suggestions.value.filter((item) => item.handling_level === 'blocking').length,
)
const advisoryCount = computed(
  () => suggestions.value.filter((item) => item.handling_level === 'advisory').length,
)

function tagType(status: string): 'success' | 'warning' | 'danger' | 'info' {
  if (['succeeded', 'completed'].includes(status)) {
    return 'success'
  }
  if (['pending', 'running', 'not_started', 'partial'].includes(status)) {
    return 'warning'
  }
  return status === 'failed' ? 'danger' : 'info'
}
function duration(value?: number | null): string {
  if (value === null || value === undefined) {
    return '—'
  }
  return value < 1000 ? `${value} ms` : `${(value / 1000).toFixed(1)} s`
}
function formatTime(value?: string | null): string {
  return value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : '—'
}
async function loadDetail(): Promise<void> {
  loading.value = true
  try {
    detail.value = await getCodeReviewTaskDetail(String(route.params.taskId))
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
  if (['pending', 'running'].includes(detail.value?.status ?? '')) {
    pollingTimer = globalThis.setTimeout(() => void loadDetail(), 3000)
  }
}
async function retry(): Promise<void> {
  if (!detail.value) {
    return
  }
  retrying.value = true
  try {
    await retryCodeReviewTask(detail.value.task_id)
    await loadDetail()
  } finally {
    retrying.value = false
  }
}
async function exportPdf(): Promise<void> {
  printing.value = true
  const previousTitle = globalThis.document.title
  globalThis.document.title = `代码审查报告-${detail.value?.commit_sha.slice(0, 8) ?? 'report'}`
  await nextTick()
  globalThis.print()
  globalThis.setTimeout(() => {
    printing.value = false
    globalThis.document.title = previousTitle
  }, 500)
}
onMounted(loadDetail)
onBeforeUnmount(() => {
  if (pollingTimer) {
    globalThis.clearTimeout(pollingTimer)
  }
})
</script>

<template>
  <AppShell>
    <div v-loading="loading" class="report-page">
      <template v-if="detail">
        <header class="report-header">
          <div>
            <p class="breadcrumb">代码审查 / 审查报告</p>
            <div class="headline">
              <h1>代码审查报告</h1>
              <ElTag type="success">多 Agent 审查</ElTag>
            </div>
            <div class="snapshot-bar">
              <span class="snapshot-field"
                ><b class="field-icon">●</b><strong>{{ detail.repository }}</strong></span
              >
              <span class="snapshot-field"
                ><b class="field-icon">⑂</b><strong>{{ sourceBranch }}</strong></span
              >
              <span class="snapshot-field"
                ><b class="field-icon">⌁</b
                ><strong>{{ detail.commit_sha.slice(0, 8) }}</strong></span
              >
              <span class="commit-message">{{ displayedCommitMessage }}</span>
              <span class="snapshot-time"
                >审查时间：{{ formatTime(detail.finished_time ?? detail.created_time) }}</span
              >
              <span>耗时：{{ duration(detail.duration_ms) }}</span>
            </div>
            <p class="source legacy-source">
              <strong>{{ detail.repository }}</strong><code>{{
                detail.commit_sha.slice(0, 8)
              }}</code
              >{{ detail.commit_message }}
            </p>
          </div>
          <div class="header-side">
            <ElTag size="large" :type="tagType(detail.status)">{{
              statusLabel[detail.status] ?? detail.status
            }}</ElTag>
            <div class="actions no-print">
              <ElButton @click="router.push({ name: 'code-review' })">返回</ElButton
              ><ElButton :loading="retrying" @click="retry">重新审查</ElButton
              ><ElButton type="primary" @click="exportPdf">导出 PDF</ElButton>
            </div>
            <small
              >审查时间：{{ formatTime(detail.finished_time ?? detail.created_time) }} · 耗时：{{
                duration(detail.duration_ms)
              }}</small
            >
          </div>
        </header>

        <section class="overview panel">
          <div>
            <strong>{{ changedFileCount }}</strong><span>变更文件</span>
          </div>
          <div>
            <strong>{{ reviewedFileCount }}</strong><span>已审查文件</span>
          </div>
          <div>
            <strong class="success">{{ coverage }}%</strong><span>审查覆盖率</span>
          </div>
          <div>
            <strong class="danger">{{ blockingCount }}</strong><span>阻塞问题</span>
          </div>
          <div>
            <strong class="advisory">{{ advisoryCount }}</strong><span>建议优化</span>
          </div>
        </section>
        <ElAlert
          v-if="detail.failure_reason"
          :title="detail.failure_reason"
          type="error"
          :closable="false"
          show-icon
        />
        <ElAlert
          v-else-if="incomplete"
          title="审查未完整完成，请以各审查维度状态为准"
          type="warning"
          :closable="false"
          show-icon
        />

        <section class="panel">
          <h2>审查维度（4）</h2>
          <div class="dimension-grid">
            <button
              v-for="item in dimensions"
              :key="item.key"
              class="dimension-card no-print"
              :class="{ active: activeDimension === item.key }"
              @click="activeDimension = item.key"
            >
              <div class="card-title">
                <strong
                  ><span class="dimension-icon">{{ item.icon }}</span
                  >{{ item.label }}</strong
                ><ElTag size="small" :type="tagType(item.status)">{{
                  statusLabel[item.status]
                }}</ElTag>
              </div>
              <template v-if="item.status !== 'not_applicable'"
                ><div class="progress-label">
                  <span>批次进度</span><b>{{ item.completed }} / {{ item.items.length }}</b>
                </div>
                <ElProgress
                  :percentage="
                    item.items.length ? Math.round((item.completed / item.items.length) * 100) : 0
                  "
                  :show-text="false"
                />
                <div class="dimension-counts">
                  <span class="danger">阻塞 {{ item.blocking }}</span>
                  <span class="advisory">建议 {{ item.advisory }}</span>
                  <span class="verification">待确认 {{ item.verification }}</span>
                </div>
                <small class="dimension-duration"
                  >◷ 耗时：{{ duration(item.duration) }}</small
                ></template
              >
              <p v-else>本次变更没有相关代码</p>
            </button>
            <article
              v-for="item in dimensions"
              :key="`print-${item.key}`"
              class="dimension-card print-only"
            >
              <div class="card-title">
                <strong>{{ item.label }}</strong><span>{{ statusLabel[item.status] }}</span>
              </div>
              <p>
                状态 {{ statusLabel[item.status] }} · 批次 {{ item.completed }}/{{
                  item.items.length
                }}
                · 阻塞 {{ item.blocking }} · 建议 {{ item.advisory }} · 待确认
                {{ item.verification }} · 耗时
                {{ duration(item.duration) }}
              </p>
            </article>
          </div>
        </section>

        <section class="panel issues">
          <h2>问题列表</h2>
          <ElTabs v-model="activeDimension" class="no-print"
            ><ElTabPane label="全部问题" name="all" /><ElTabPane
              v-for="item in dimensionConfigs"
              :key="item.key"
              :label="`${item.label} ${countIssues(item.key, () => true)}`"
              :name="item.key"
          /></ElTabs>
          <div class="filters no-print">
            <ElSelect v-model="levelFilter"
              ><ElOption label="全部处理等级" value="all" /><ElOption
                label="阻塞问题"
                value="blocking" /><ElOption label="建议优化" value="advisory" /></ElSelect
            ><ElSelect v-model="conclusionFilter"
              ><ElOption label="全部审查结论" value="all" /><ElOption
                label="依据充分"
                value="supported" /><ElOption
                label="待人工确认"
                value="needs_human_verification" /></ElSelect
            ><ElInput v-model="pathFilter" placeholder="搜索文件路径或问题描述" clearable />
          </div>
          <h2 class="print-only">审查问题（{{ filteredSuggestions.length }}）</h2>
          <div v-if="filteredSuggestions.length" class="issue-list">
            <article
              v-for="(item, index) in filteredSuggestions"
              :key="`${item.code_location}-${index}`"
              class="issue-item"
            >
              <header>
                <span class="chevron">›</span
                ><ElTag :type="item.handling_level === 'blocking' ? 'danger' : 'warning'">{{
                  item.handling_level === 'blocking' ? '阻塞' : '建议'
                }}</ElTag
                ><ElTag type="info">{{ dimensionLabel[issueDimension(item)] }}</ElTag
                ><ElTag :type="item.conclusion === 'supported' ? 'success' : 'warning'">{{
                  item.conclusion === 'supported' ? '结论明确' : '待人工确认'
                }}</ElTag
                ><strong>{{ item.problem_and_impact.split(/[。；]/)[0] }}</strong
                ><code>{{ item.code_location }}</code>
              </header>
              <div class="issue-detail">
                <div>
                  <b>违反的规范</b>
                  <p>{{ item.rule }}</p>
                </div>
                <div>
                  <b>问题及影响</b>
                  <p>{{ item.problem_and_impact }}</p>
                </div>
                <div>
                  <b>代码证据</b>
                  <pre>{{ item.evidence }}</pre>
                </div>
                <div>
                  <b>修改建议</b>
                  <p>{{ item.recommendation }}</p>
                </div>
              </div>
            </article>
          </div>
          <p v-else class="empty">当前筛选条件下没有审查问题</p>
        </section>
      </template>
    </div>
  </AppShell>
</template>

<style scoped lang="scss">
.report-page {
  min-height: 500px;
  color: #172033;
}
.report-header {
  position: relative;
  display: flex;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 16px;
  padding-bottom: 42px;
}
.breadcrumb {
  color: #667085;
  margin: 0 0 16px;
}
.headline {
  display: flex;
  align-items: center;
  gap: 12px;
}
h1 {
  margin: 0;
  font-size: 30px;
}
h2 {
  margin: 0 0 16px;
  font-size: 18px;
}
.source {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  color: #667085;
}
.legacy-source,
.header-side small {
  display: none;
}
.snapshot-bar {
  position: absolute;
  right: 0;
  bottom: 6px;
  left: 0;
  display: flex;
  align-items: center;
  gap: 0;
  min-width: 0;
  color: #344054;
  font-size: 13px;
}
.snapshot-field {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0 14px;
  border-right: 1px solid #d0d5dd;
  white-space: nowrap;
}
.snapshot-field:first-child {
  padding-left: 0;
}
.field-icon {
  color: #172033;
}
.commit-message {
  overflow: hidden;
  flex: 1;
  padding: 0 14px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.snapshot-time {
  margin-left: auto;
  padding-right: 16px;
  white-space: nowrap;
}
.source code {
  padding: 4px 8px;
  border-radius: 6px;
  background: #f2f4f7;
}
.header-side {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 12px;
}
.header-side small {
  color: #667085;
}
.actions {
  display: flex;
  gap: 8px;
}
.panel {
  margin-bottom: 16px;
  padding: 18px;
  border: 1px solid #dfe5ef;
  border-radius: 12px;
  background: #fff;
}
.overview {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  padding: 0;
}
.overview > div {
  display: grid;
  place-items: center;
  gap: 4px;
  padding: 20px 12px;
  border-right: 1px solid #e6eaf0;
}
.overview > div:last-child {
  border: 0;
}
.overview strong {
  font-size: 25px;
}
.overview span {
  color: #667085;
}
.success {
  color: #087443;
}
.danger {
  color: #d92d20;
}
.advisory {
  color: #175cd3;
}
.verification {
  color: #b54708;
}
.dimension-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}
.dimension-card {
  min-width: 0;
  padding: 16px;
  border: 1px solid #dfe5ef;
  border-radius: 10px;
  background: #fff;
  color: inherit;
  text-align: left;
}
button.dimension-card {
  cursor: pointer;
}
.dimension-card.active {
  border-color: #2667ff;
  box-shadow: 0 0 0 1px #2667ff;
}
.card-title,
.progress-label {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.card-title strong {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.dimension-icon {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  border-radius: 8px;
  background: #eef4ff;
  color: #2667ff;
  font-size: 17px;
}
.progress-label {
  margin: 18px 0 8px;
  font-size: 13px;
}
.dimension-counts {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  margin: 14px 0;
  font-size: 13px;
}
.dimension-duration {
  display: block;
}
.dimension-card p,
.dimension-card small {
  color: #667085;
}
.filters {
  display: grid;
  grid-template-columns: 190px 220px minmax(260px, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}
.issue-list {
  display: grid;
  gap: 12px;
}
.issue-item {
  overflow: hidden;
  border: 1px solid #dfe5ef;
  border-radius: 10px;
}
.issue-item > header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  background: #fafbfc;
}
.issue-item header strong {
  flex: 1;
}
.issue-item header code {
  color: #344054;
  overflow-wrap: anywhere;
}
.chevron {
  font-size: 22px;
  transform: rotate(90deg);
}
.issue-detail {
  display: grid;
  grid-template-columns: 1fr 1fr;
}
.issue-detail > div {
  padding: 14px 18px;
  border-top: 1px solid #e6eaf0;
}
.issue-detail > div:nth-child(odd) {
  border-right: 1px solid #e6eaf0;
}
.issue-detail p {
  margin: 8px 0 0;
  line-height: 1.6;
  white-space: pre-wrap;
}
.issue-detail pre {
  margin: 8px 0 0;
  padding: 12px;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
  border-radius: 6px;
  background: #f6f8fa;
  color: #9b1c1c;
}
.empty {
  padding: 24px;
  color: #667085;
  text-align: center;
}
.print-only {
  display: none;
}
@media (max-width: 1100px) {
  .dimension-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .overview {
    grid-template-columns: repeat(3, 1fr);
  }
  .report-header {
    flex-direction: column;
    padding-bottom: 0;
  }
  .snapshot-bar {
    position: static;
    flex-wrap: wrap;
    gap: 10px 0;
    margin-top: 16px;
  }
  .commit-message {
    min-width: 260px;
  }
  .header-side {
    align-items: flex-start;
  }
}
@media (max-width: 720px) {
  .dimension-grid,
  .overview,
  .issue-detail,
  .filters {
    grid-template-columns: 1fr;
  }
  .overview > div {
    border-right: 0;
    border-bottom: 1px solid #e6eaf0;
  }
  .issue-detail > div:nth-child(odd) {
    border-right: 0;
  }
  .issue-item > header {
    flex-wrap: wrap;
  }
}
@media print {
  :global(.app-sidebar) {
    display: none !important;
  }
  :global(.app-shell) {
    display: block !important;
    background: #fff !important;
  }
  :global(.app-content) {
    padding: 0 !important;
  }
  .no-print {
    display: none !important;
  }
  .print-only {
    display: block !important;
  }
  .panel {
    break-inside: avoid;
    box-shadow: none;
  }
  .issue-item {
    break-inside: avoid;
  }
  .report-page {
    font-size: 10pt;
  }
  .dimension-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .issue-detail {
    grid-template-columns: 1fr 1fr;
  }
  @page {
    size: A4 portrait;
    margin: 12mm;
  }
}
</style>
