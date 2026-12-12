<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'

import { getTokenAnalysis, type TokenAnalysisData } from '@/api/tokenAnalysis'
import AppShell from '@/components/appShell/AppShell.vue'
import { useAuthStore } from '@/stores/auth'

import { summarizeTokenUsage } from './tokenAnalysis'

type TabName = 'overview' | 'context' | 'tasks' | 'experiment'
type ModelCall = TokenAnalysisData['calls'][number]
type ContextFile = TokenAnalysisData['files'][number]

const tokenData = reactive<TokenAnalysisData>({
  generatedAt: '',
  source: '正在同步数据库',
  importedCount: 0,
  duplicateCount: 0,
  calls: [],
  files: [],
})
let refreshTimer: number | undefined
let refreshing = false

const refreshTokenData = async () => {
  if (refreshing) {
    return
  }
  refreshing = true
  try {
    Object.assign(tokenData, await getTokenAnalysis())
  } finally {
    refreshing = false
  }
}

onMounted(() => {
  void refreshTokenData()
  refreshTimer = globalThis.setInterval(() => void refreshTokenData(), 15_000)
})
onUnmounted(() => refreshTimer && globalThis.clearInterval(refreshTimer))

const activeTab = ref<TabName>('overview')
const loadedTabs = ref<Set<TabName>>(new Set(['overview']))
const selectedRange = ref('30d')
const selectedModel = ref('全部模型')
const contextType = ref('全部类型')
const contextStatus = ref('全部状态')
const selectedCall = ref<ModelCall>()
const selectedFile = ref<ContextFile>()
const callPage = ref(1)
const callPageSize = ref(20)
const authStore = useAuthStore()
const currentMemberName = computed(
  () => authStore.user?.display_name ?? authStore.user?.username ?? '未知',
)

const models = computed(() => [...new Set(tokenData.calls.map((item) => item.model))])
const fileTypes = computed(() => [...new Set(tokenData.files.map((item) => item.type))])
const rangeDays = computed(() => Number.parseInt(selectedRange.value, 10))
const rangeStart = computed(() => Date.now() - rangeDays.value * 86400000)
const filteredCalls = computed(() =>
  tokenData.calls.filter((item) => {
    const inRange = Date.parse(item.createdAt) >= rangeStart.value
    const modelMatch = selectedModel.value === '全部模型' || item.model === selectedModel.value
    return inRange && modelMatch
  }),
)
const filteredFiles = computed(() =>
  tokenData.files.filter((item) => {
    const typeMatch = contextType.value === '全部类型' || item.type === contextType.value
    const statusMatch =
      contextStatus.value === '全部状态' ||
      (contextStatus.value === '已读取' ? item.loaded : !item.loaded)
    return typeMatch && statusMatch
  }),
)
const pagedCalls = computed(() => {
  const start = (callPage.value - 1) * callPageSize.value
  return filteredCalls.value.slice(start, start + callPageSize.value)
})

watch([selectedRange, selectedModel, callPageSize], () => (callPage.value = 1))

const tokenSummary = computed(() => summarizeTokenUsage(filteredCalls.value))
const inputTokens = computed(() => tokenSummary.value.inputTokens)
const outputTokens = computed(() => tokenSummary.value.outputTokens)
const cachedTokens = computed(() => tokenSummary.value.cachedInputTokens)
const knownTotalCalls = computed(() =>
  filteredCalls.value.filter((item) => item.inputTokens !== null && item.outputTokens !== null),
)
const actualTokens = computed(() => tokenSummary.value.actualTokens)
const averageTokens = computed(() =>
  knownTotalCalls.value.length ? actualTokens.value / knownTotalCalls.value.length : 0,
)
const knownDurationCalls = computed(() =>
  filteredCalls.value.filter((item) => item.durationSeconds !== null),
)
const averageDuration = computed(() =>
  knownDurationCalls.value.length
    ? knownDurationCalls.value.reduce((sum, item) => sum + (item.durationSeconds ?? 0), 0) /
      knownDurationCalls.value.length
    : null,
)
const unattributedCalls = computed(
  () => filteredCalls.value.filter((item) => item.taskId === null).length,
)
const loadedFiles = computed(() => tokenData.files.filter((item) => item.loaded))

const trend = computed(() => {
  const daily = new Map<string, number>()
  for (const item of knownTotalCalls.value) {
    const label = item.createdAt.slice(5, 10).replace('-', '/')
    daily.set(label, (daily.get(label) ?? 0) + (item.inputTokens ?? 0) + (item.outputTokens ?? 0))
  }
  return [...daily].map(([label, value]) => ({ label, demand: value }))
})
const maxTrend = computed(() => Math.max(1, ...trend.value.map((item) => item.demand)))
const trendPoints = computed(() =>
  trend.value
    .map((item, index) => {
      const step = trend.value.length > 1 ? 570 / (trend.value.length - 1) : 0
      return `${50 + index * step},${190 - (item.demand / maxTrend.value) * 145}`
    })
    .join(' '),
)
const modelUsage = computed(() =>
  models.value.map((model) => ({
    model,
    value: filteredCalls.value
      .filter((item) => item.model === model)
      .reduce((sum, item) => sum + (item.inputTokens ?? 0) + (item.outputTokens ?? 0), 0),
  })),
)
const maxModelUsage = computed(() => Math.max(1, ...modelUsage.value.map((item) => item.value)))
const experimentId = computed(
  () => tokenData.calls.find((item) => item.experimentId !== null)?.experimentId ?? null,
)
const experimentCalls = computed(() =>
  experimentId.value
    ? tokenData.calls.filter((item) => item.experimentId === experimentId.value)
    : [],
)
const experimentTotal = (strategy: ModelCall['strategy']) =>
  experimentCalls.value
    .filter((item) => item.strategy === strategy)
    .reduce((sum, item) => sum + (item.inputTokens ?? 0) + (item.outputTokens ?? 0), 0)
const fullExperimentTokens = computed(() => experimentTotal('full'))
const demandExperimentTokens = computed(() => experimentTotal('on-demand'))
const experimentSaving = computed(() => fullExperimentTokens.value - demandExperimentTokens.value)
const experimentSavingRate = computed(() =>
  fullExperimentTokens.value ? (experimentSaving.value / fullExperimentTokens.value) * 100 : 0,
)

const formatNumber = (value: number) => Math.round(value).toLocaleString('zh-CN')
const formatUnknown = (value: number | null) => (value === null ? '未知' : formatNumber(value))
const formatDate = (value: string) =>
  value
    ? new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' }).format(
        new Date(value),
      )
    : '未知'

const onTabChange = (name: string | number) => loadedTabs.value.add(String(name) as TabName)
const closeFileDialog = () => (selectedFile.value = undefined)
const closeCallDialog = () => (selectedCall.value = undefined)
</script>

<template>
  <AppShell>
    <section class="page-heading">
      <div>
        <p>CODEX USAGE OBSERVABILITY</p>
        <h1>Token 分析中心</h1>
        <span>数据来自当前工作区 Codex 真实调用日志，一条记录对应一次实际调用。</span>
      </div>
      <div class="source-badge">
        <i></i><span>{{ tokenData.source }}</span
        ><b>{{ formatDate(tokenData.generatedAt) }}</b>
      </div>
    </section>

    <div class="analysis-panel">
      <ElTabs v-model="activeTab" @tab-change="onTabChange">
        <ElTabPane label="数据总览" name="overview">
          <template v-if="loadedTabs.has('overview')">
            <div class="filter-bar">
              <ElSelect v-model="selectedRange" aria-label="时间范围">
                <ElOption label="最近 7 天" value="7d" /><ElOption
                  label="最近 30 天"
                  value="30d"
                /><ElOption label="最近 90 天" value="90d" />
              </ElSelect>
              <ElSelect v-model="selectedModel" aria-label="模型">
                <ElOption label="全部模型" value="全部模型" /><ElOption
                  v-for="model in models"
                  :key="model"
                  :label="model"
                  :value="model"
                />
              </ElSelect>
              <span
                >{{ filteredCalls.length }} 次调用 · 已去重 {{ tokenData.duplicateCount }} 条</span
              >
            </div>

            <div class="stats-grid">
              <article>
                <span>实际总 Token</span><strong>{{ formatNumber(actualTokens) }}</strong
                ><small>输入 + 输出</small>
              </article>
              <article>
                <span>输入 Token</span><strong>{{ formatNumber(inputTokens) }}</strong
                ><small>{{ tokenSummary.knownInputCount }} 次调用用量已知</small>
              </article>
              <article>
                <span>输出 Token</span><strong>{{ formatNumber(outputTokens) }}</strong
                ><small>{{ tokenSummary.knownOutputCount }} 次调用用量已知</small>
              </article>
              <article>
                <span>缓存输入 Token</span><strong>{{ formatNumber(cachedTokens) }}</strong
                ><small>不重复计入实际总量</small>
              </article>
            </div>

            <div class="chart-grid">
              <article class="chart-card trend-card">
                <header>
                  <div>
                    <h2>实际 Token 趋势</h2>
                    <p>按模型调用日期汇总已知的输入与输出</p>
                  </div>
                </header>
                <div v-if="!trend.length" class="empty">所选范围暂无真实记录</div>
                <svg v-else viewBox="0 0 650 230" role="img" aria-label="实际 Token 趋势">
                  <g class="grid-lines">
                    <path v-for="y in [45, 90, 135, 180]" :key="y" :d="`M40 ${y}H630`" />
                  </g>
                  <polyline :points="trendPoints" />
                  <g v-for="(item, index) in trend" :key="item.label">
                    <circle
                      :cx="50 + index * (trend.length > 1 ? 570 / (trend.length - 1) : 0)"
                      :cy="190 - (item.demand / maxTrend) * 145"
                      r="4"
                    />
                    <text
                      :x="50 + index * (trend.length > 1 ? 570 / (trend.length - 1) : 0)"
                      y="218"
                      text-anchor="middle"
                    >
                      {{ item.label }}
                    </text>
                  </g>
                </svg>
              </article>
              <article class="chart-card">
                <header>
                  <div>
                    <h2>模型用量</h2>
                    <p>模型调用按模型汇总</p>
                  </div>
                </header>
                <div class="bar-list">
                  <div v-for="item in modelUsage" :key="item.model">
                    <span>{{ item.model }}</span>
                    <div><i :style="{ width: `${(item.value / maxModelUsage) * 100}%` }"></i></div>
                    <b>{{ formatNumber(item.value) }}</b>
                  </div>
                </div>
              </article>
              <article class="chart-card summary-card">
                <header>
                  <div>
                    <h2>执行概况</h2>
                    <p>从工具事件与时间戳计算</p>
                  </div>
                </header>
                <dl>
                  <div>
                    <dt>未归因调用</dt>
                    <dd>{{ unattributedCalls }}</dd>
                  </div>
                  <div>
                    <dt>平均 Token</dt>
                    <dd>{{ formatNumber(averageTokens) }}</dd>
                  </div>
                  <div>
                    <dt>平均耗时</dt>
                    <dd>
                      {{ averageDuration === null ? '未知' : `${averageDuration.toFixed(1)} 秒` }}
                    </dd>
                  </div>
                  <div>
                    <dt>已识别读取文件</dt>
                    <dd>{{ loadedFiles.length }}</dd>
                  </div>
                </dl>
              </article>
              <article class="chart-card note-card">
                <header>
                  <div>
                    <h2>数据口径</h2>
                    <p>仅统计日志中能够确认的真实用量</p>
                  </div>
                </header>
                <p>
                  实际总 Token = 输入 Token + 输出
                  Token。缓存输入单独展示，不重复累加；缺失用量保留为未知，
                  不按零计算。没有任务编号的调用仍计入项目总量，并标记为未归因。
                </p>
              </article>
            </div>
          </template>
        </ElTabPane>

        <ElTabPane label="上下文分析" name="context">
          <template v-if="loadedTabs.has('context')">
            <div class="stats-grid">
              <article>
                <span>扫描项目文件</span><strong>{{ tokenData.files.length }}</strong>
              </article>
              <article>
                <span>日志识别为已读取</span><strong>{{ loadedFiles.length }}</strong>
              </article>
              <article>
                <span>已加载文件 Token</span
                ><strong>{{
                  formatNumber(loadedFiles.reduce((sum, item) => sum + (item.tokens ?? 0), 0))
                }}</strong>
              </article>
              <article>
                <span>按需未加载 Token</span
                ><strong>{{
                  formatNumber(
                    tokenData.files
                      .filter((item) => !item.loaded)
                      .reduce((sum, item) => sum + (item.tokens ?? 0), 0),
                  )
                }}</strong>
              </article>
            </div>
            <div class="filter-bar">
              <ElSelect v-model="contextType"
                ><ElOption label="全部类型" value="全部类型" /><ElOption
                  v-for="type in fileTypes"
                  :key="type"
                  :label="type"
                  :value="type" /></ElSelect
              ><ElSelect v-model="contextStatus"
                ><ElOption label="全部状态" value="全部状态" /><ElOption
                  label="已读取"
                  value="已读取" /><ElOption label="未识别" value="未识别"
              /></ElSelect>
            </div>
            <ElTable :data="filteredFiles" stripe height="560"
              ><ElTableColumn prop="name" label="文件名称" min-width="160" /><ElTableColumn
                prop="path"
                label="文件路径"
                min-width="280"
                show-overflow-tooltip
              /><ElTableColumn prop="type" label="类型" width="90" /><ElTableColumn
                label="Token"
                width="90"
                ><template #default="scope">{{
                  formatUnknown(scope.row.tokens)
                }}</template></ElTableColumn
              ><ElTableColumn label="状态" width="100"
                ><template #default="scope"
                  ><ElTag :type="scope.row.loaded ? 'success' : 'info'">{{
                    scope.row.loaded ? '已读取' : '未识别'
                  }}</ElTag></template
                ></ElTableColumn
              ><ElTableColumn prop="reason" label="数据依据" min-width="180" /><ElTableColumn
                prop="reads"
                label="命中次数"
                width="90"
              /><ElTableColumn label="操作" width="80"
                ><template #default="scope"
                  ><ElButton link type="primary" @click="selectedFile = scope.row"
                    >详情</ElButton
                  ></template
                ></ElTableColumn
              ></ElTable
            >
          </template>
        </ElTabPane>

        <ElTabPane label="任务记录" name="tasks">
          <template v-if="loadedTabs.has('tasks')">
            <div class="stats-grid">
              <article>
                <span>实际模型调用</span><strong>{{ filteredCalls.length }}</strong>
              </article>
              <article>
                <span>实际总 Token</span><strong>{{ formatNumber(actualTokens) }}</strong>
              </article>
              <article>
                <span>未归因调用</span><strong>{{ unattributedCalls }}</strong>
              </article>
              <article>
                <span>平均耗时</span
                ><strong>{{
                  averageDuration === null ? '未知' : `${averageDuration.toFixed(1)} 秒`
                }}</strong>
              </article>
            </div>
            <ElTable :data="pagedCalls" stripe height="560"
              ><ElTableColumn
                prop="providerCallId"
                label="调用 ID"
                min-width="150"
                show-overflow-tooltip
              /><ElTableColumn label="任务" min-width="180" show-overflow-tooltip
                ><template #default="scope">{{
                  scope.row.taskName ?? '未归因'
                }}</template></ElTableColumn
              ><ElTableColumn label="成员" width="90"
                ><template #default>{{ currentMemberName }}</template></ElTableColumn
              ><ElTableColumn prop="model" label="模型" width="150" /><ElTableColumn
                prop="inputTokens"
                label="输入 Token"
                width="110"
                ><template #default="scope">{{
                  formatUnknown(scope.row.inputTokens)
                }}</template></ElTableColumn
              ><ElTableColumn prop="outputTokens" label="输出 Token" width="110"
                ><template #default="scope">{{
                  formatUnknown(scope.row.outputTokens)
                }}</template></ElTableColumn
              ><ElTableColumn prop="cachedInputTokens" label="缓存 Token" width="110"
                ><template #default="scope">{{
                  formatUnknown(scope.row.cachedInputTokens)
                }}</template></ElTableColumn
              ><ElTableColumn label="实际总 Token" width="120"
                ><template #default="scope">{{
                  scope.row.inputTokens === null || scope.row.outputTokens === null
                    ? '未知'
                    : formatNumber(scope.row.inputTokens + scope.row.outputTokens)
                }}</template></ElTableColumn
              ><ElTableColumn label="类型" width="90"
                ><template #default="scope">{{
                  scope.row.retryOf ? '重试' : '调用'
                }}</template></ElTableColumn
              ><ElTableColumn label="操作" width="80"
                ><template #default="scope"
                  ><ElButton link type="primary" @click="selectedCall = scope.row"
                    >详情</ElButton
                  ></template
                ></ElTableColumn
              ></ElTable
            >
            <div class="table-footer">
              <span>共 {{ filteredCalls.length }} 次真实调用</span>
              <ElPagination
                v-model:current-page="callPage"
                v-model:page-size="callPageSize"
                :page-sizes="[20, 50, 100]"
                :total="filteredCalls.length"
                layout="sizes, prev, pager, next"
              />
            </div>
          </template>
        </ElTabPane>

        <ElTabPane label="对照实验" name="experiment">
          <template v-if="loadedTabs.has('experiment')">
            <template v-if="experimentId">
              <div class="stats-grid experiment-stats">
                <article>
                  <span>全量上下文实际用量</span
                  ><strong>{{ formatNumber(fullExperimentTokens) }}</strong>
                </article>
                <article>
                  <span>按需加载实际用量</span
                  ><strong>{{ formatNumber(demandExperimentTokens) }}</strong>
                </article>
                <article>
                  <span>实际用量差</span><strong>{{ formatNumber(experimentSaving) }}</strong>
                </article>
                <article>
                  <span>实际节省率</span><strong>{{ experimentSavingRate.toFixed(1) }}%</strong>
                </article>
              </div>
              <div class="experiment-empty">
                <strong>{{ experimentId }}</strong>
                <p>
                  同一任务和模型的两组实际调用记录直接比较。这里展示的是实际用量差，不与理论上下文节省量混算。
                </p>
              </div>
            </template>
            <div v-else class="experiment-empty">
              <strong>暂无真实对照实验记录</strong>
              <p>日志中没有可确认的实验标识，因此不生成实验数据。</p>
            </div>
          </template>
        </ElTabPane>
      </ElTabs>
    </div>

    <ElDialog
      :model-value="Boolean(selectedFile)"
      title="文件读取记录"
      width="520"
      @update:model-value="closeFileDialog"
      ><dl v-if="selectedFile" class="detail-list">
        <div>
          <dt>文件</dt>
          <dd>{{ selectedFile.name }}</dd>
        </div>
        <div>
          <dt>路径</dt>
          <dd>{{ selectedFile.path }}</dd>
        </div>
        <div>
          <dt>加载依据</dt>
          <dd>{{ selectedFile.reason }}</dd>
        </div>
        <div>
          <dt>读取次数</dt>
          <dd>{{ selectedFile.reads }} 次</dd>
        </div>
        <div>
          <dt>Token / 范围</dt>
          <dd>{{ formatUnknown(selectedFile.tokens) }} / {{ selectedFile.range ?? '未读取' }}</dd>
        </div>
      </dl></ElDialog
    >
    <ElDialog
      :model-value="Boolean(selectedCall)"
      title="模型调用详情"
      width="600"
      @update:model-value="closeCallDialog"
      ><dl v-if="selectedCall" class="detail-list">
        <div>
          <dt>调用 ID</dt>
          <dd>{{ selectedCall.providerCallId }}</dd>
        </div>
        <div>
          <dt>调用时间</dt>
          <dd>{{ formatDate(selectedCall.createdAt) }}</dd>
        </div>
        <div>
          <dt>项目 / 任务</dt>
          <dd>
            {{ selectedCall.projectName }} /
            {{ selectedCall.taskName ?? '未归因' }}
          </dd>
        </div>
        <div>
          <dt>成员</dt>
          <dd>{{ currentMemberName }}</dd>
        </div>
        <div>
          <dt>输入 / 输出</dt>
          <dd>
            {{ formatUnknown(selectedCall.inputTokens) }} /
            {{ formatUnknown(selectedCall.outputTokens) }}
          </dd>
        </div>
        <div>
          <dt>缓存输入</dt>
          <dd>
            {{ formatUnknown(selectedCall.cachedInputTokens) }}（{{
              selectedCall.cacheIncludedInInput === null
                ? '口径未知'
                : selectedCall.cacheIncludedInInput
                  ? '已包含在输入中'
                  : '未包含在输入中'
            }}）
          </dd>
        </div>
        <div>
          <dt>调用类型</dt>
          <dd>{{ selectedCall.retryOf ? `重试：${selectedCall.retryOf}` : '首次调用' }}</dd>
        </div>
      </dl></ElDialog
    >
  </AppShell>
</template>

<style scoped lang="scss">
.page-heading {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin-bottom: 24px;
}
.page-heading p {
  margin: 0 0 8px;
  color: #2563eb;
  font: 700 12px/1 monospace;
  letter-spacing: 0.16em;
}
.page-heading h1 {
  margin: 0 0 10px;
  color: #172033;
  font-size: 32px;
}
.page-heading span {
  color: #708096;
}
.source-badge {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  border: 1px solid #ccebdc;
  border-radius: 10px;
  background: #f0fdf7;
}
.source-badge i {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #10b981;
}
.source-badge b {
  color: #059669;
  font-size: 12px;
}
.analysis-panel {
  padding: 4px 24px 28px;
  border: 1px solid #e3e9f2;
  border-radius: 16px;
  background: white;
  box-shadow: 0 12px 36px #1720330a;
}
.filter-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 18px 0;
}
.filter-bar .el-select {
  width: 180px;
}
.filter-bar > span {
  margin-left: auto;
  color: #64748b;
}
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}
.stats-grid article {
  padding: 20px;
  border: 1px solid #e5eaf2;
  border-radius: 12px;
  background: #fbfcfe;
}
.stats-grid span,
.stats-grid small {
  display: block;
  color: #7b8799;
}
.stats-grid strong {
  display: block;
  margin: 10px 0 8px;
  color: #172033;
  font-size: 26px;
}
.chart-grid {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 16px;
}
.chart-card {
  min-height: 280px;
  padding: 20px;
  border: 1px solid #e5eaf2;
  border-radius: 12px;
}
.chart-card h2 {
  margin: 0;
  color: #1e293b;
  font-size: 17px;
}
.chart-card header p {
  margin: 6px 0;
  color: #94a3b8;
  font-size: 13px;
}
.trend-card svg {
  width: 100%;
  height: 220px;
}
.grid-lines path {
  stroke: #e9edf4;
}
.trend-card polyline {
  fill: none;
  stroke: #2563eb;
  stroke-width: 3;
}
.trend-card circle {
  fill: #2563eb;
}
.trend-card text {
  fill: #94a3b8;
  font-size: 11px;
}
.bar-list {
  margin-top: 30px;
}
.bar-list > div {
  display: grid;
  grid-template-columns: 100px 1fr 80px;
  align-items: center;
  gap: 10px;
  margin: 18px 0;
  color: #64748b;
  font-size: 13px;
}
.bar-list > div > div {
  height: 10px;
  border-radius: 6px;
  background: #edf1f6;
  overflow: hidden;
}
.bar-list i {
  display: block;
  height: 100%;
  border-radius: 6px;
  background: #2563eb;
}
.summary-card dl,
.detail-list {
  margin: 22px 0 0;
}
.summary-card dl div,
.detail-list div {
  display: flex;
  justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid #edf1f6;
}
.summary-card dt,
.detail-list dt {
  color: #7b8799;
}
.summary-card dd,
.detail-list dd {
  margin: 0;
  font-weight: 700;
}
.note-card > p {
  margin-top: 24px;
  color: #64748b;
  line-height: 1.8;
}
.empty,
.experiment-empty {
  display: grid;
  place-items: center;
  min-height: 210px;
  color: #94a3b8;
}
.experiment-empty {
  margin: 20px;
  padding: 80px;
  text-align: center;
  border: 1px dashed #cad3df;
  border-radius: 12px;
}
.experiment-empty strong {
  color: #334155;
  font-size: 20px;
}
.experiment-empty p {
  max-width: 620px;
  line-height: 1.8;
}
.el-table {
  margin-top: 16px;
}
.table-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-top: 16px;
  color: #64748b;
}
@media (max-width: 900px) {
  .stats-grid,
  .chart-grid {
    grid-template-columns: 1fr 1fr;
  }
  .page-heading {
    align-items: flex-start;
    flex-direction: column;
    gap: 18px;
  }
}
@media (max-width: 640px) {
  .stats-grid,
  .chart-grid {
    grid-template-columns: 1fr;
  }
  .filter-bar {
    align-items: stretch;
    flex-direction: column;
  }
  .filter-bar .el-select {
    width: 100%;
  }
  .table-footer {
    align-items: flex-start;
    flex-direction: column;
  }
  .page-heading h1 {
    font-size: 26px;
  }
}
</style>
