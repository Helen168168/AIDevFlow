<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getCodeReviewTaskDetail, type CodeReviewTaskDetail } from '@/api/codeReview'
import AppShell from '@/components/appShell/AppShell.vue'
import {
  buildFileExecutionResults,
  buildFileReviewResults,
  hasIncompleteReview,
  prioritizeFilesWithSuggestions,
} from './codeReviewDetail'

defineOptions({ name: 'CodeReviewDetailView' })
const route = useRoute()
const router = useRouter()
const loading = ref(false)
const detail = ref<CodeReviewTaskDetail | null>(null)
let pollingTimer: ReturnType<typeof globalThis.setTimeout> | null = null
const latestAttempt = computed(() => detail.value?.attempts?.at(-1) ?? null)
const batches = computed(() => latestAttempt.value?.batch_executions ?? [])
const files = computed(() => buildFileReviewResults(detail.value?.report, batches.value))
const executionFiles = computed(() => buildFileExecutionResults(batches.value))
const combinedFiles = computed(() => {
  const executions = new Map(executionFiles.value.map((item) => [item.path, item.batches]))
  return prioritizeFilesWithSuggestions(
    files.value.map((file) => ({ ...file, executions: executions.get(file.path) ?? [] })),
  )
})
const fileStatusFilter = ref('all')
const filteredFiles = computed(() =>
  fileStatusFilter.value === 'all'
    ? combinedFiles.value
    : combinedFiles.value.filter((file) => file.status === fileStatusFilter.value),
)
const filePage = ref(1)
const filePageSize = ref(10)
const batchPage = ref(1)
const batchPageSize = ref(10)
const pagedFiles = computed(() => {
  const start = (filePage.value - 1) * filePageSize.value
  return filteredFiles.value.slice(start, start + filePageSize.value)
})
const pagedBatches = computed(() => executionFiles.value)
const suggestions = computed(() => detail.value?.report?.suggestions ?? [])
const incompleteReview = computed(() => hasIncompleteReview(detail.value?.report, batches.value))
const summaryStatus = computed(() => {
  if (detail.value?.status === 'succeeded' && incompleteReview.value) {
    return { label: '审查不完整', type: 'warning' as const }
  }
  const status = detail.value?.status ?? ''
  return { label: statusLabels[status] ?? status, type: tagType(status) }
})
const statusLabels: Record<string, string> = {
  pending: '等待中',
  running: '审查中',
  succeeded: '已完成',
  failed: '失败',
}
const batchLabels: Record<string, string> = {
  not_started: '未开始',
  running: '执行中',
  completed: '已完成',
  failed: '失败',
}
const fileStatus = {
  completed: { label: '已审完', type: 'success' },
  partial: { label: '部分审完', type: 'warning' },
  failed: { label: '执行失败', type: 'danger' },
  unreviewed: { label: '未审查', type: 'info' },
  unknown: { label: '无法确认', type: 'info' },
} as const
const prUrl = computed(() =>
  detail.value
    ? `https://github.com/${detail.value.repository}/pull/${detail.value.pull_request_number}`
    : '#',
)
const reviewSource = computed(() => {
  if (detail.value?.repository === 'local/staged') {
    return '本地暂存区'
  }
  if (detail.value) {
    return `${detail.value.repository} · PR #${detail.value.pull_request_number}`
  }
  return '代码变更'
})
watch([filteredFiles, filePageSize], () => {
  filePage.value = Math.min(
    filePage.value,
    Math.max(1, Math.ceil(filteredFiles.value.length / filePageSize.value)),
  )
})
watch(fileStatusFilter, () => {
  filePage.value = 1
})
function tagType(status: string): 'success' | 'warning' | 'danger' | 'info' {
  if (['succeeded', 'completed'].includes(status)) {
    return 'success'
  }
  if (['pending', 'running', 'not_started'].includes(status)) {
    return 'warning'
  }
  return status === 'failed' ? 'danger' : 'info'
}
function duration(value?: number | null): string {
  if (value === null || value === undefined) {
    return '—'
  }
  return value < 1000 ? `${value} ms` : `${(value / 1000).toFixed(2)} s`
}
function tokens(value?: number | null): string {
  return value === null || value === undefined ? '—' : value.toLocaleString('zh-CN')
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
  if (detail.value?.status === 'pending' || detail.value?.status === 'running') {
    pollingTimer = globalThis.setTimeout(() => {
      pollingTimer = null
      void loadDetail()
    }, 3000)
  }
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
    <section class="heading">
      <div>
        <p>CODE REVIEW DETAIL</p>
        <h1>代码审查详情</h1>
        <span>报告结果、文件审核状态和执行记录集中展示。</span>
      </div>
      <div class="actions">
        <ElButton @click="router.push({ name: 'code-review' })">返回列表</ElButton
        ><ElButton type="primary" :loading="loading" @click="loadDetail">刷新</ElButton>
      </div>
    </section>
    <div v-loading="loading" class="detail">
      <template v-if="detail">
        <div class="summary-row">
          <section class="card report summary-report">
            <div class="title">
              <div>
                <h2>报告结果 · {{ reviewSource }}</h2>
                <p>{{ detail.commit_message }}</p>
                <div class="report-meta">
                  <span>{{
                    detail.report ? `共 ${suggestions.length} 条审核建议` : '尚未生成完整报告'
                  }}</span>
                  <code>{{ detail.commit_sha.slice(0, 8) }}</code>
                  <ElLink
                    v-if="detail.repository !== 'local/staged'"
                    :href="prUrl"
                    target="_blank"
                    type="primary"
                    >查看 PR ↗</ElLink
                  >
                </div>
              </div>
              <ElTag :type="summaryStatus.type">{{ summaryStatus.label }}</ElTag>
            </div>
            <ElAlert
              v-if="detail.failure_reason"
              :title="detail.failure_reason"
              type="error"
              :closable="false"
              show-icon
            />
            <ElAlert
              v-else-if="detail.status === 'succeeded' && incompleteReview"
              title="部分文件未完成审查，请以下方文件状态和失败原因为准"
              type="warning"
              :closable="false"
              show-icon
            />
            <ElAlert
              v-else-if="detail.status === 'succeeded' && !suggestions.length"
              title="本次审核未发现有充分依据的问题"
              type="success"
              :closable="false"
              show-icon
            />
          </section>

          <section class="card usage-card">
            <h2>Token 消耗汇总</h2>
            <div class="run-info">
              <div>
                <span>模型</span><strong>{{ latestAttempt?.model ?? '—' }}</strong>
              </div>
              <div>
                <span>总耗时</span><strong>{{ duration(detail.duration_ms) }}</strong>
              </div>
              <div>
                <span>输入 Token</span><strong>{{ tokens(detail.usage.input_tokens) }}</strong>
              </div>
              <div>
                <span>输出 Token</span><strong>{{ tokens(detail.usage.output_tokens) }}</strong>
              </div>
            </div>
          </section>
        </div>

        <section class="card">
          <div class="title">
            <div>
              <h2>文件审核结果与执行记录</h2>
              <p>同一文件跨批次的审核和执行信息已合并展示</p>
            </div>
            <div class="table-tools">
              <span class="muted"
                >{{ filteredFiles.length }} / {{ combinedFiles.length }} 个文件</span
              >
              <ElSelect v-model="fileStatusFilter" aria-label="状态筛选" class="status-filter">
                <ElOption label="全部状态" value="all" />
                <ElOption label="已审完" value="completed" />
                <ElOption label="部分审完" value="partial" />
                <ElOption label="执行失败" value="failed" />
                <ElOption label="未审查" value="unreviewed" />
                <ElOption label="无法确认" value="unknown" />
              </ElSelect>
            </div>
          </div>
          <ElTable :data="pagedFiles" empty-text="暂无可展示的文件审核结果" class="result-table">
            <ElTableColumn label="文件" min-width="240">
              <template #default="scope"
                ><code class="path">{{ scope.row.path }}</code></template
              >
            </ElTableColumn>
            <ElTableColumn label="状态" width="110">
              <template #default="scope"
                ><ElTag :type="fileStatus[scope.row.status].type">{{
                  fileStatus[scope.row.status].label
                }}</ElTag></template
              >
            </ElTableColumn>
            <ElTableColumn label="改动行号" min-width="220">
              <template #default="scope"
                ><div class="cell-lines">
                  <span
                    v-for="range in scope.row.ranges.length ? scope.row.ranges : ['无行号信息']"
                    :key="range"
                    >{{ range }}</span
                  >
                </div></template
              >
            </ElTableColumn>
            <ElTableColumn label="失败或未审原因" min-width="220">
              <template #default="scope"
                ><div v-if="scope.row.reasons.length" class="cell-lines">
                  <span v-for="reason in scope.row.reasons" :key="reason">{{ reason }}</span>
                </div>
                <span v-else>—</span></template
              >
            </ElTableColumn>
            <ElTableColumn label="预计输入 Token" min-width="170">
              <template #default="scope"
                ><div class="cell-lines">
                  <span v-for="batch in scope.row.executions" :key="batch.batchNumber"
                    >批次 {{ batch.batchNumber }}：{{ tokens(batch.estimatedInputTokens) }}</span
                  ><span v-if="!scope.row.executions.length">—</span>
                </div></template
              >
            </ElTableColumn>
            <ElTableColumn label="耗时" min-width="140">
              <template #default="scope"
                ><div class="cell-lines">
                  <span v-for="batch in scope.row.executions" :key="batch.batchNumber"
                    >批次 {{ batch.batchNumber }}：{{ duration(batch.durationMs) }}</span
                  ><span v-if="!scope.row.executions.length">—</span>
                </div></template
              >
            </ElTableColumn>
            <ElTableColumn label="建议" min-width="360">
              <template #default="scope">
                <div v-if="scope.row.suggestions.length" class="suggestion-list">
                  <div
                    v-for="(item, index) in scope.row.suggestions"
                    :key="`${item.code_location}-${index}`"
                    class="suggestion-item"
                  >
                    <div>
                      <ElTag
                        :type="item.conclusion === 'supported' ? 'danger' : 'warning'"
                        size="small"
                        effect="plain"
                        >{{ item.conclusion === 'supported' ? '依据充分' : '需人工验证' }}</ElTag
                      >
                      <ElTag
                        :type="item.handling_level === 'blocking' ? 'danger' : 'info'"
                        size="small"
                        effect="plain"
                        >{{
                          item.handling_level === 'blocking' ? '必须处理' : '改进建议'
                        }}</ElTag><code>{{ item.code_location }}</code>
                    </div>
                    <p><b>规则：</b>{{ item.rule }}</p>
                    <p><b>问题：</b>{{ item.problem_and_impact }}</p>
                    <p><b>依据：</b>{{ item.evidence }}</p>
                    <p><b>建议：</b>{{ item.recommendation }}</p>
                  </div>
                </div>
                <span v-else>—</span>
              </template>
            </ElTableColumn>
          </ElTable>
          <ElPagination
            v-if="filteredFiles.length"
            v-model:current-page="filePage"
            v-model:page-size="filePageSize"
            :page-sizes="[10, 20, 50]"
            :total="filteredFiles.length"
            layout="total, sizes, prev, pager, next, jumper"
            class="pagination"
          />
        </section>

        <section v-if="false" class="card execution">
          <ElCollapse>
            <ElCollapseItem name="execution">
              <template #title
                ><div class="collapse-title">
                  <strong>执行记录</strong>
                  <span
                    >{{ executionFiles.length }} 个文件 /
                    {{ batches.length }} 个批次，默认折叠</span
                  >
                </div></template
              >
              <ElTable :data="pagedBatches" empty-text="旧任务未保存批次执行记录" border>
                <ElTableColumn label="文件" min-width="240">
                  <template #default="scope"
                    ><code class="path">{{ scope.row.path }}</code></template
                  >
                </ElTableColumn>
                <ElTableColumn label="批次与状态" min-width="190">
                  <template #default="scope">
                    <div class="execution-values">
                      <div v-for="batch in scope.row.batches" :key="batch.batchNumber">
                        <span
                          >批次 {{ batch.batchNumber }} ·
                          {{ batch.side === 'frontend' ? '前端' : '后端' }}</span
                        >
                        <ElTag :type="tagType(batch.status)" size="small">{{
                          batchLabels[batch.status] ?? batch.status
                        }}</ElTag>
                      </div>
                    </div>
                  </template>
                </ElTableColumn>
                <ElTableColumn label="耗时" min-width="140">
                  <template #default="scope"
                    ><div class="execution-values">
                      <span v-for="batch in scope.row.batches" :key="batch.batchNumber"
                        >批次 {{ batch.batchNumber }}：{{ duration(batch.durationMs) }}</span
                      >
                    </div></template
                  >
                </ElTableColumn>
                <ElTableColumn label="预计输入 Token" min-width="170">
                  <template #default="scope"
                    ><div class="execution-values">
                      <span v-for="batch in scope.row.batches" :key="batch.batchNumber"
                        >批次 {{ batch.batchNumber }}：{{
                          tokens(batch.estimatedInputTokens)
                        }}</span
                      >
                    </div></template
                  >
                </ElTableColumn>
                <ElTableColumn label="改动行号" min-width="230">
                  <template #default="scope">
                    <div class="execution-values">
                      <div v-for="batch in scope.row.batches" :key="batch.batchNumber">
                        <span>批次 {{ batch.batchNumber }}：{{ batch.range }}</span>
                      </div>
                    </div>
                  </template>
                </ElTableColumn>
                <ElTableColumn label="失败原因" min-width="200">
                  <template #default="scope">
                    <div
                      v-if="scope.row.batches.some((batch) => batch.error)"
                      class="execution-values error"
                    >
                      <span
                        v-for="batch in scope.row.batches.filter((item) => item.error)"
                        :key="batch.batchNumber"
                        >批次 {{ batch.batchNumber }}：{{ batch.error }}</span
                      >
                    </div>
                    <span v-else>—</span>
                  </template>
                </ElTableColumn>
              </ElTable>
              <ElPagination
                v-if="executionFiles.length"
                v-model:current-page="batchPage"
                v-model:page-size="batchPageSize"
                :page-sizes="[10, 20, 50]"
                :total="executionFiles.length"
                layout="total, sizes, prev, pager, next, jumper"
                class="pagination"
              />
              <div class="run-info">
                <div>
                  <span>模型</span><strong>{{ latestAttempt?.model ?? '—' }}</strong>
                </div>
                <div>
                  <span>总耗时</span><strong>{{ duration(detail.duration_ms) }}</strong>
                </div>
                <div>
                  <span>输入 Token</span><strong>{{ tokens(detail.usage.input_tokens) }}</strong>
                </div>
                <div>
                  <span>输出 Token</span><strong>{{ tokens(detail.usage.output_tokens) }}</strong>
                </div>
              </div>
            </ElCollapseItem>
          </ElCollapse>
        </section>
      </template>
    </div>
  </AppShell>
</template>

<style scoped lang="scss">
.heading,
.top,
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
  font-size: 32px;
}
.heading span,
.top p,
.muted,
.report p,
.title p,
.meta,
.collapse-title span {
  color: #7b879a;
}
.actions,
.meta,
.ranges {
  display: flex;
  align-items: center;
  gap: 12px;
}
.detail {
  min-height: 320px;
  color: #172033;
}
.card {
  margin-bottom: 16px;
  padding: 20px;
  border: 1px solid #e3e9f2;
  border-radius: 12px;
  background: #fff;
}
.card h2 {
  margin: 0;
  font-size: 17px;
}
.summary-row {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(420px, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}
.summary-row .card {
  min-width: 0;
  margin-bottom: 0;
}
.summary-report {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.report-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 10px;
  color: #7b879a;
  font-size: 13px;
}
.top {
  align-items: flex-start;
}
.top p,
.report p,
.title p {
  margin: 6px 0 0;
}
.report .el-alert {
  margin-top: 16px;
}
.table-tools {
  display: flex;
  align-items: center;
  gap: 12px;
}
.status-filter {
  width: 140px;
}
.result-table {
  margin-top: 16px;
}
.result-table :deep(.el-table__cell) {
  padding: 10px;
}
.result-table :deep(.el-table__cell > .cell) {
  padding: 0;
}
.path {
  overflow-wrap: anywhere;
  font-weight: 700;
}
.cell-lines,
.execution-values {
  display: grid;
  gap: 6px;
}
.cell-lines span,
.execution-values span {
  color: #7b879a;
}
.execution-values > div {
  display: flex;
  align-items: center;
  gap: 8px;
}
.expanded-content {
  padding: 12px 20px;
}
.pagination {
  justify-content: flex-end;
  margin-top: 16px;
}
.error {
  color: #f56c6c;
}
.suggestion-list {
  display: grid;
  gap: 10px;
}
.suggestion-item {
  padding-bottom: 10px;
  border-bottom: 1px solid #e3e9f2;
}
.suggestion-item:last-child {
  padding-bottom: 0;
  border-bottom: 0;
}
.suggestion-item > div {
  display: flex;
  align-items: center;
  gap: 8px;
}
.suggestion-item p {
  margin: 6px 0 0;
  line-height: 1.5;
  white-space: pre-wrap;
}
.execution {
  padding-top: 4px;
  padding-bottom: 4px;
}
.collapse-title {
  display: flex;
  align-items: center;
  gap: 12px;
}
.collapse-title strong {
  font-size: 17px;
}
.collapse-title span {
  font-size: 12px;
  font-weight: 400;
}
.run-info {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-top: 16px;
}
.run-info > div {
  padding: 14px;
  border-radius: 8px;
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
@media (max-width: 1100px) {
  .summary-row {
    grid-template-columns: 1fr;
  }
}
@media (max-width: 820px) {
  .heading,
  .top,
  .top {
    align-items: flex-start;
    flex-direction: column;
  }
  .run-info {
    grid-template-columns: 1fr;
  }
}
</style>
