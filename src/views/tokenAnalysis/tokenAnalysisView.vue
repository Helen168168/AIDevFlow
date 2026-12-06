<script setup lang="ts">
import { computed, ref } from 'vue'
import tokenData from 'virtual:token-analysis-data'

import AppShell from '@/components/appShell/AppShell.vue'

type TabName = 'overview' | 'context' | 'tasks' | 'experiment'
type Task = (typeof tokenData.tasks)[number]
type ContextFile = (typeof tokenData.files)[number]

const activeTab = ref<TabName>('overview')
const loadedTabs = ref<Set<TabName>>(new Set(['overview']))
const selectedRange = ref('30d')
const selectedModel = ref('全部模型')
const contextType = ref('全部类型')
const contextStatus = ref('全部状态')
const selectedTask = ref<Task>()
const selectedFile = ref<ContextFile>()

const models = computed(() => [...new Set(tokenData.tasks.map((item) => item.model))])
const fileTypes = computed(() => [...new Set(tokenData.files.map((item) => item.type))])
const rangeDays = computed(() => Number.parseInt(selectedRange.value, 10))
const rangeStart = computed(() => Date.now() - rangeDays.value * 86400000)
const filteredTasks = computed(() =>
  tokenData.tasks.filter((item) => {
    const inRange = Date.parse(item.startedAt) >= rangeStart.value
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

const inputTokens = computed(() => filteredTasks.value.reduce((sum, item) => sum + item.input, 0))
const outputTokens = computed(() => filteredTasks.value.reduce((sum, item) => sum + item.output, 0))
const cachedTokens = computed(() =>
  filteredTasks.value.reduce((sum, item) => sum + (item.cache ?? 0), 0),
)
const actualTokens = computed(() => inputTokens.value + outputTokens.value)
const averageTokens = computed(() =>
  filteredTasks.value.length ? actualTokens.value / filteredTasks.value.length : 0,
)
const averageDuration = computed(() =>
  filteredTasks.value.length
    ? filteredTasks.value.reduce((sum, item) => sum + item.duration, 0) / filteredTasks.value.length
    : 0,
)
const toolCalls = computed(() => filteredTasks.value.reduce((sum, item) => sum + item.tools, 0))
const loadedFiles = computed(() => tokenData.files.filter((item) => item.loaded))

const trend = computed(() => {
  const allowed = new Set(
    filteredTasks.value.map((item) => item.startedAt.slice(5, 10).replace('-', '/')),
  )
  return tokenData.trend.filter((item) => allowed.has(item.label))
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
    value: filteredTasks.value
      .filter((item) => item.model === model)
      .reduce((sum, item) => sum + item.input + item.output, 0),
  })),
)
const maxModelUsage = computed(() => Math.max(1, ...modelUsage.value.map((item) => item.value)))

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
const closeTaskDialog = () => (selectedTask.value = undefined)
</script>

<template>
  <AppShell>
    <section class="page-heading">
      <div>
        <p>CODEX USAGE OBSERVABILITY</p>
        <h1>Token 分析中心</h1>
        <span>数据来自本机 Codex 会话日志，仅统计当前 AIDevFlow 工作区。</span>
      </div>
      <div class="source-badge">
        <i></i><span>真实日志快照</span><b>{{ formatDate(tokenData.generatedAt) }}</b>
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
              <span>{{ filteredTasks.length }} 个真实会话</span>
            </div>

            <div class="stats-grid">
              <article>
                <span>实际总 Token</span><strong>{{ formatNumber(actualTokens) }}</strong
                ><small>输入 + 输出</small>
              </article>
              <article>
                <span>输入 Token</span><strong>{{ formatNumber(inputTokens) }}</strong
                ><small>日志原始字段</small>
              </article>
              <article>
                <span>输出 Token</span><strong>{{ formatNumber(outputTokens) }}</strong
                ><small>日志原始字段</small>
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
                    <p>按 Codex 会话日期汇总输入与输出</p>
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
                    <p>真实会话按模型汇总</p>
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
                    <dt>工具调用</dt>
                    <dd>{{ toolCalls }}</dd>
                  </div>
                  <div>
                    <dt>平均 Token</dt>
                    <dd>{{ formatNumber(averageTokens) }}</dd>
                  </div>
                  <div>
                    <dt>平均耗时</dt>
                    <dd>{{ averageDuration.toFixed(1) }} min</dd>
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
                    <p>不推测日志没有记录的字段</p>
                  </div>
                </header>
                <p>
                  实际总 Token = 输入 Token + 输出 Token。缓存输入单独展示，不重复累加。文件级
                  Token、返工、质量检查、人工验收和对照实验无法从当前日志可靠归因，均标记为未知。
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
                <span>文件级 Token</span><strong>未知</strong
                ><small>Codex 日志未提供文件级归因</small>
              </article>
              <article>
                <span>读取范围</span><strong>未知</strong><small>仅统计工具参数中的路径</small>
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
                ><template #default>未知</template></ElTableColumn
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
                <span>真实会话</span><strong>{{ filteredTasks.length }}</strong>
              </article>
              <article>
                <span>实际总 Token</span><strong>{{ formatNumber(actualTokens) }}</strong>
              </article>
              <article>
                <span>工具调用</span><strong>{{ toolCalls }}</strong>
              </article>
              <article>
                <span>平均耗时</span><strong>{{ averageDuration.toFixed(1) }} min</strong>
              </article>
            </div>
            <ElTable :data="filteredTasks" stripe height="560"
              ><ElTableColumn
                prop="name"
                label="会话名称"
                min-width="220"
                show-overflow-tooltip
              /><ElTableColumn prop="model" label="模型" width="120" /><ElTableColumn
                prop="input"
                label="输入 Token"
                width="110"
                ><template #default="scope">{{
                  formatNumber(scope.row.input)
                }}</template></ElTableColumn
              ><ElTableColumn prop="output" label="输出 Token" width="110"
                ><template #default="scope">{{
                  formatNumber(scope.row.output)
                }}</template></ElTableColumn
              ><ElTableColumn prop="cache" label="缓存 Token" width="110"
                ><template #default="scope">{{
                  formatUnknown(scope.row.cache)
                }}</template></ElTableColumn
              ><ElTableColumn label="实际总 Token" width="120"
                ><template #default="scope">{{
                  formatNumber(scope.row.input + scope.row.output)
                }}</template></ElTableColumn
              ><ElTableColumn prop="duration" label="耗时/min" width="90" /><ElTableColumn
                prop="tools"
                label="工具调用"
                width="90"
              /><ElTableColumn label="质量/验收" width="110"
                ><template #default>未知 / 未知</template></ElTableColumn
              ><ElTableColumn label="操作" width="80"
                ><template #default="scope"
                  ><ElButton link type="primary" @click="selectedTask = scope.row"
                    >详情</ElButton
                  ></template
                ></ElTableColumn
              ></ElTable
            >
          </template>
        </ElTabPane>

        <ElTabPane label="对照实验" name="experiment">
          <template v-if="loadedTabs.has('experiment')"
            ><div class="experiment-empty">
              <strong>暂无真实对照实验记录</strong>
              <p>
                当前 Codex
                日志没有“同任务、同模型、同初始代码、同验收标准”的成对实验标识，因此不生成推测数据。
              </p>
            </div></template
          >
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
          <dt>日志依据</dt>
          <dd>{{ selectedFile.reason }}</dd>
        </div>
        <div>
          <dt>工具参数命中</dt>
          <dd>{{ selectedFile.reads }} 次</dd>
        </div>
        <div>
          <dt>Token / 范围</dt>
          <dd>未知 / 未知</dd>
        </div>
      </dl></ElDialog
    >
    <ElDialog
      :model-value="Boolean(selectedTask)"
      title="Codex 会话详情"
      width="600"
      @update:model-value="closeTaskDialog"
      ><dl v-if="selectedTask" class="detail-list">
        <div>
          <dt>会话</dt>
          <dd>{{ selectedTask.name }}</dd>
        </div>
        <div>
          <dt>开始时间</dt>
          <dd>{{ formatDate(selectedTask.startedAt) }}</dd>
        </div>
        <div>
          <dt>模型</dt>
          <dd>{{ selectedTask.model }}</dd>
        </div>
        <div>
          <dt>输入 / 输出</dt>
          <dd>{{ formatNumber(selectedTask.input) }} / {{ formatNumber(selectedTask.output) }}</dd>
        </div>
        <div>
          <dt>缓存输入</dt>
          <dd>{{ formatUnknown(selectedTask.cache) }}</dd>
        </div>
        <div>
          <dt>工具调用</dt>
          <dd>{{ selectedTask.tools }}</dd>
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
  .page-heading h1 {
    font-size: 26px;
  }
}
</style>
