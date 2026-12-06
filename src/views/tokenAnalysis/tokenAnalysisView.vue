<script setup lang="ts">
import { computed, ref } from 'vue'

import AppShell from '@/components/appShell/AppShell.vue'

type TabName = 'overview' | 'context' | 'tasks' | 'experiment'

interface ContextFile {
  name: string
  path: string
  type: string
  tokens: number
  loaded: boolean
  reason: string
  reads: number
  range: string
  task: string
}

interface TaskRecord {
  id: number
  name: string
  type: string
  model: string
  input: number
  output: number
  cache: number | null
  duration: number
  tools: number
  rework: number
  quality: '通过' | '未通过'
  acceptance: '通过' | '待验收'
}

const activeTab = ref<TabName>('overview')
const loadedTabs = ref<Set<TabName>>(new Set(['overview']))
const selectedRange = ref('30d')
const selectedModel = ref('全部模型')
const selectedTaskType = ref('全部任务')
const contextTask = ref('全部任务')
const contextType = ref('全部类型')
const contextStatus = ref('全部状态')
const selectedTask = ref<TaskRecord>()
const selectedFile = ref<ContextFile>()

const trend = [
  { label: '11/07', full: 18400, demand: 7200 },
  { label: '11/12', full: 23100, demand: 8500 },
  { label: '11/17', full: 20800, demand: 7900 },
  { label: '11/22', full: 27600, demand: 10300 },
  { label: '11/27', full: 25200, demand: 9100 },
  { label: '12/02', full: 31900, demand: 11800 },
  { label: '12/06', full: 29400, demand: 10600 },
]

const contextFiles: ContextFile[] = [
  {
    name: 'AGENTS.md',
    path: '/AGENTS.md',
    type: '开发规范',
    tokens: 1820,
    loaded: true,
    reason: '仓库规则必读',
    reads: 8,
    range: '全文',
    task: 'Token 分析中心',
  },
  {
    name: 'tokenAnalysis.md',
    path: '/docs/tokenAnalysis.md',
    type: '需求文档',
    tokens: 1460,
    loaded: true,
    reason: '当前任务输入',
    reads: 3,
    range: '全文',
    task: 'Token 分析中心',
  },
  {
    name: 'routes.ts',
    path: '/src/router/routes.ts',
    type: '源代码',
    tokens: 980,
    loaded: true,
    reason: '新增页面路由',
    reads: 2,
    range: '1–68',
    task: 'Token 分析中心',
  },
  {
    name: 'permission.ts',
    path: '/src/stores/permission.ts',
    type: '源代码',
    tokens: 1680,
    loaded: true,
    reason: '复用动态路由',
    reads: 2,
    range: '1–59',
    task: 'Token 分析中心',
  },
  {
    name: 'AppShell.vue',
    path: '/src/components/appShell/AppShell.vue',
    type: '公共组件',
    tokens: 2420,
    loaded: true,
    reason: '复用系统布局',
    reads: 1,
    range: '全文',
    task: 'Token 分析中心',
  },
  {
    name: 'personnelView.vue',
    path: '/src/views/personnel/personnelView.vue',
    type: '业务页面',
    tokens: 3150,
    loaded: false,
    reason: '与当前任务无关',
    reads: 0,
    range: '—',
    task: 'Token 分析中心',
  },
  {
    name: 'routeConfigView.vue',
    path: '/src/views/system/routeConfigView.vue',
    type: '业务页面',
    tokens: 2860,
    loaded: false,
    reason: '无需修改路由配置页',
    reads: 0,
    range: '—',
    task: 'Token 分析中心',
  },
  {
    name: 'businessA.ts',
    path: '/src/api/businessA.ts',
    type: 'API 模块',
    tokens: 1260,
    loaded: false,
    reason: '无接口关联',
    reads: 0,
    range: '—',
    task: 'Token 分析中心',
  },
]

const tasks: TaskRecord[] = [
  {
    id: 1,
    name: '实现 Token 分析中心',
    type: '功能开发',
    model: 'GPT-5',
    input: 18640,
    output: 7280,
    cache: 4200,
    duration: 42,
    tools: 16,
    rework: 1,
    quality: '通过',
    acceptance: '通过',
  },
  {
    id: 2,
    name: '优化整体架构图',
    type: '页面优化',
    model: 'GPT-5',
    input: 12480,
    output: 5360,
    cache: 2800,
    duration: 31,
    tools: 12,
    rework: 2,
    quality: '通过',
    acceptance: '通过',
  },
  {
    id: 3,
    name: '认证路由诊断',
    type: '问题诊断',
    model: 'GPT-5',
    input: 8350,
    output: 2410,
    cache: null,
    duration: 18,
    tools: 7,
    rework: 0,
    quality: '通过',
    acceptance: '通过',
  },
  {
    id: 4,
    name: '公共表格重构',
    type: '功能开发',
    model: 'GPT-5 mini',
    input: 15220,
    output: 6190,
    cache: 3100,
    duration: 49,
    tools: 19,
    rework: 1,
    quality: '通过',
    acceptance: '待验收',
  },
  {
    id: 5,
    name: '请求层异常修复',
    type: '问题修复',
    model: 'GPT-5 mini',
    input: 9780,
    output: 3280,
    cache: 1900,
    duration: 24,
    tools: 10,
    rework: 0,
    quality: '通过',
    acceptance: '通过',
  },
]

const contextBars = [
  { label: '需求文档', value: 14600, color: '#3b82f6' },
  { label: '开发规范', value: 9800, color: '#06b6d4' },
  { label: '源代码', value: 32600, color: '#8b5cf6' },
  { label: '公共组件', value: 12800, color: '#10b981' },
  { label: '配置文件', value: 7600, color: '#f59e0b' },
]

const fullContextTokens = computed(() => contextFiles.reduce((sum, item) => sum + item.tokens, 0))
const loadedContextTokens = computed(() =>
  contextFiles.filter((item) => item.loaded).reduce((sum, item) => sum + item.tokens, 0),
)
const unloadedContextTokens = computed(() => fullContextTokens.value - loadedContextTokens.value)
const theoreticalSavingRate = computed(() => unloadedContextTokens.value / fullContextTokens.value)
const overviewTasks = computed(() =>
  tasks.filter((item) => {
    const modelMatch = selectedModel.value === '全部模型' || item.model === selectedModel.value
    const typeMatch = selectedTaskType.value === '全部任务' || item.type === selectedTaskType.value
    return modelMatch && typeMatch
  }),
)
const filteredTrend = computed(() => (selectedRange.value === '7d' ? trend.slice(-3) : trend))
const totalActualTokens = computed(() =>
  overviewTasks.value.reduce((sum, item) => sum + item.input + item.output, 0),
)
const completionRate = computed(
  () => tasks.filter((item) => item.acceptance === '通过').length / tasks.length,
)
const averageTokens = computed(() => totalActualTokens.value / tasks.length)
const averageDuration = computed(
  () => tasks.reduce((sum, item) => sum + item.duration, 0) / tasks.length,
)
const maxTrend = computed(() => Math.max(...filteredTrend.value.map((item) => item.full)))
const trendPoints = (key: 'full' | 'demand') =>
  filteredTrend.value
    .map((item, index) => {
      const step = filteredTrend.value.length > 1 ? 570 / (filteredTrend.value.length - 1) : 0
      return `${50 + index * step},${190 - (item[key] / maxTrend.value) * 145}`
    })
    .join(' ')

const filteredFiles = computed(() =>
  contextFiles.filter((item) => {
    const taskMatch = contextTask.value === '全部任务' || item.task === contextTask.value
    const typeMatch = contextType.value === '全部类型' || item.type === contextType.value
    const statusMatch =
      contextStatus.value === '全部状态' ||
      (contextStatus.value === '已加载' ? item.loaded : !item.loaded)
    return taskMatch && typeMatch && statusMatch
  }),
)

const formatNumber = (value: number) => Math.round(value).toLocaleString('zh-CN')
const formatPercent = (value: number) => `${(value * 100).toFixed(1)}%`
const formatCache = (value: number | null) => (value === null ? '未知' : formatNumber(value))

const onTabChange = (name: string | number) => {
  loadedTabs.value.add(String(name) as TabName)
}

const closeFileDialog = () => {
  selectedFile.value = undefined
}

const closeTaskDialog = () => {
  selectedTask.value = undefined
}
</script>

<template>
  <AppShell>
    <section class="page-heading">
      <div>
        <p>AI CONTEXT OBSERVABILITY</p>
        <h1>Token 分析中心</h1>
        <span>用确定性统计验证按需加载策略，区分理论上下文节省与实际模型消耗。</span>
      </div>
      <div class="strategy-badge"><i></i><span>按需加载策略</span><b>运行中</b></div>
    </section>

    <div class="analysis-panel">
      <ElTabs v-model="activeTab" class="analysis-tabs" @tab-change="onTabChange">
        <ElTabPane label="数据总览" name="overview">
          <template v-if="loadedTabs.has('overview')">
            <div class="filter-bar">
              <ElSelect v-model="selectedRange" aria-label="时间范围"
                ><ElOption label="最近 7 天" value="7d" /><ElOption
                  label="最近 30 天"
                  value="30d" /><ElOption label="最近 90 天" value="90d"
              /></ElSelect>
              <ElSelect v-model="selectedModel" aria-label="模型"
                ><ElOption label="全部模型" value="全部模型" /><ElOption
                  label="GPT-5"
                  value="GPT-5" /><ElOption label="GPT-5 mini" value="GPT-5 mini"
              /></ElSelect>
              <ElSelect v-model="selectedTaskType" aria-label="任务类型"
                ><ElOption label="全部任务" value="全部任务" /><ElOption
                  label="功能开发"
                  value="功能开发" /><ElOption label="页面优化" value="页面优化" /><ElOption
                  label="问题修复"
                  value="问题修复"
              /></ElSelect>
              <span>筛选条件用于当前总览周期</span>
            </div>
            <div class="stats-grid">
              <article>
                <span>实际累计 Token</span><strong>{{ formatNumber(totalActualTokens) }}</strong
                ><small>输入 + 输出，不重复累加缓存</small>
              </article>
              <article>
                <span>全量上下文 Token</span><strong>{{ formatNumber(fullContextTokens) }}</strong
                ><small>理论可加载上下文</small>
              </article>
              <article>
                <span>按需加载 Token</span><strong>{{ formatNumber(loadedContextTokens) }}</strong
                ><small>当前实际读取上下文</small>
              </article>
              <article class="highlight">
                <span>理论上下文节省率</span
                ><strong>{{ formatPercent(theoreticalSavingRate) }}</strong
                ><small>节省 {{ formatNumber(unloadedContextTokens) }} Token</small>
              </article>
            </div>
            <div class="chart-grid">
              <article class="chart-card trend-card">
                <header>
                  <div>
                    <h2>Token 消耗趋势</h2>
                    <p>全量加载与按需加载历史对比</p>
                  </div>
                  <div class="legend">
                    <span class="full">全量加载</span><span class="demand">按需加载</span>
                  </div>
                </header>
                <svg viewBox="0 0 650 230" role="img" aria-label="Token 消耗趋势折线图">
                  <g class="grid-lines">
                    <path v-for="y in [45, 90, 135, 180]" :key="y" :d="`M40 ${y}H630`" />
                  </g>
                  <polyline :points="trendPoints('full')" class="full-line" />
                  <polyline :points="trendPoints('demand')" class="demand-line" />
                  <g v-for="(item, index) in filteredTrend" :key="item.label">
                    <circle
                      :cx="
                        50 +
                        index * (filteredTrend.length > 1 ? 570 / (filteredTrend.length - 1) : 0)
                      "
                      :cy="190 - (item.demand / maxTrend) * 145"
                      r="4"
                    />
                    <text
                      :x="
                        50 +
                        index * (filteredTrend.length > 1 ? 570 / (filteredTrend.length - 1) : 0)
                      "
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
                    <h2>上下文加载占比</h2>
                    <p>已加载与未加载上下文</p>
                  </div>
                </header>
                <div class="donut-wrap">
                  <div
                    class="donut"
                    :style="{ '--loaded': `${(1 - theoreticalSavingRate) * 360}deg` }"
                  >
                    <div>
                      <strong>{{ formatPercent(1 - theoreticalSavingRate) }}</strong><span
                        >已加载</span
                      >
                    </div>
                  </div>
                  <ul>
                    <li>
                      <i class="loaded"></i>已加载 <b>{{ formatNumber(loadedContextTokens) }}</b>
                    </li>
                    <li>
                      <i></i>未加载 <b>{{ formatNumber(unloadedContextTokens) }}</b>
                    </li>
                  </ul>
                </div>
              </article>
              <article class="chart-card context-chart">
                <header>
                  <div>
                    <h2>上下文类型消耗</h2>
                    <p>不同类型的 Token 规模</p>
                  </div>
                </header>
                <div class="bar-list">
                  <div v-for="item in contextBars" :key="item.label">
                    <span>{{ item.label }}</span>
                    <div>
                      <i :style="{ width: `${item.value / 326}%`, background: item.color }"></i>
                    </div>
                    <b>{{ formatNumber(item.value) }}</b>
                  </div>
                </div>
              </article>
              <article class="chart-card insight-card">
                <header>
                  <div>
                    <h2>策略结论</h2>
                    <p>确定性统计，不调用 AI</p>
                  </div>
                </header>
                <strong>按需加载有效</strong>
                <p>
                  当前样本中，理论上下文减少
                  {{ formatPercent(theoreticalSavingRate) }}。该值不等于实际模型 Token
                  节省率，后者需要同任务、同模型的对照实验验证。
                </p>
                <div><span>理论口径</span><b>上下文文件 Token</b></div>
                <div><span>实际口径</span><b>输入 + 输出 Token</b></div>
              </article>
            </div>
          </template>
        </ElTabPane>

        <ElTabPane label="上下文分析" name="context">
          <template v-if="loadedTabs.has('context')">
            <div class="stats-grid compact">
              <article>
                <span>已加载 Token</span><strong>{{ formatNumber(loadedContextTokens) }}</strong>
              </article>
              <article>
                <span>未加载 Token</span><strong>{{ formatNumber(unloadedContextTokens) }}</strong>
              </article>
              <article>
                <span>理论节省率</span><strong>{{ formatPercent(theoreticalSavingRate) }}</strong>
              </article>
              <article>
                <span>文件数量</span><strong>{{ contextFiles.length }}</strong>
              </article>
            </div>
            <div class="comparison">
              <div>
                <span>全量上下文</span><strong>{{ formatNumber(fullContextTokens) }}</strong
                ><i style="width: 100%"></i>
              </div>
              <div>
                <span>按需上下文</span><strong>{{ formatNumber(loadedContextTokens) }}</strong
                ><i :style="{ width: `${(loadedContextTokens / fullContextTokens) * 100}%` }"></i>
              </div>
            </div>
            <div class="filter-bar">
              <ElSelect v-model="contextTask"
                ><ElOption label="全部任务" value="全部任务" /><ElOption
                  label="Token 分析中心"
                  value="Token 分析中心" /></ElSelect
              ><ElSelect v-model="contextType"
                ><ElOption label="全部类型" value="全部类型" /><ElOption
                  v-for="type in [...new Set(contextFiles.map((item) => item.type))]"
                  :key="type"
                  :label="type"
                  :value="type" /></ElSelect
              ><ElSelect v-model="contextStatus"
                ><ElOption label="全部状态" value="全部状态" /><ElOption
                  label="已加载"
                  value="已加载" /><ElOption label="未加载" value="未加载"
              /></ElSelect>
            </div>
            <ElTable :data="filteredFiles" stripe
              ><ElTableColumn prop="name" label="文件名称" min-width="150" /><ElTableColumn
                prop="path"
                label="文件路径"
                min-width="220"
                show-overflow-tooltip
              /><ElTableColumn prop="type" label="类型" width="110" /><ElTableColumn
                prop="tokens"
                label="Token"
                width="100"
                ><template #default="scope">{{
                  formatNumber(scope.row.tokens)
                }}</template></ElTableColumn
              ><ElTableColumn label="状态" width="100"
                ><template #default="scope"
                  ><ElTag :type="scope.row.loaded ? 'success' : 'info'">{{
                    scope.row.loaded ? '已加载' : '未加载'
                  }}</ElTag></template
                ></ElTableColumn
              ><ElTableColumn
                prop="reason"
                label="加载原因"
                min-width="180"
                show-overflow-tooltip
              /><ElTableColumn prop="reads" label="读取次数" width="90" /><ElTableColumn
                prop="range"
                label="读取范围"
                width="100"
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
            <div class="stats-grid compact">
              <article>
                <span>任务数量</span><strong>{{ tasks.length }}</strong>
              </article>
              <article>
                <span>完成率</span><strong>{{ formatPercent(completionRate) }}</strong>
              </article>
              <article>
                <span>平均 Token</span><strong>{{ formatNumber(averageTokens) }}</strong>
              </article>
              <article>
                <span>平均耗时</span><strong>{{ averageDuration.toFixed(1) }} min</strong>
              </article>
            </div>
            <ElTable :data="tasks" stripe
              ><ElTableColumn prop="name" label="任务名称" min-width="180" /><ElTableColumn
                prop="model"
                label="模型"
                width="110"
              /><ElTableColumn prop="input" label="输入 Token" width="110"
                ><template #default="scope">{{
                  formatNumber(scope.row.input)
                }}</template></ElTableColumn
              ><ElTableColumn prop="output" label="输出 Token" width="110"
                ><template #default="scope">{{
                  formatNumber(scope.row.output)
                }}</template></ElTableColumn
              ><ElTableColumn prop="cache" label="缓存 Token" width="110"
                ><template #default="scope">{{
                  formatCache(scope.row.cache)
                }}</template></ElTableColumn
              ><ElTableColumn label="总 Token" width="110"
                ><template #default="scope">{{
                  formatNumber(scope.row.input + scope.row.output)
                }}</template></ElTableColumn
              ><ElTableColumn prop="duration" label="耗时/min" width="90" /><ElTableColumn
                prop="tools"
                label="工具调用"
                width="90"
              /><ElTableColumn prop="rework" label="返工" width="70" /><ElTableColumn
                prop="quality"
                label="质量检查"
                width="100"
              /><ElTableColumn prop="acceptance" label="人工验收" width="100" /><ElTableColumn
                label="操作"
                width="80"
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
          <template v-if="loadedTabs.has('experiment')">
            <div class="experiment-note">相同任务 · 相同模型版本 · 相同初始代码 · 相同验收标准</div>
            <div class="experiment-grid">
              <article>
                <header>
                  <span>CONTROL</span>
                  <h2>全量加载</h2>
                </header>
                <dl>
                  <div>
                    <dt>上下文文件</dt>
                    <dd>48 个</dd>
                  </div>
                  <div>
                    <dt>输入 Token</dt>
                    <dd>36,800</dd>
                  </div>
                  <div>
                    <dt>输出 Token</dt>
                    <dd>7,420</dd>
                  </div>
                  <div>
                    <dt>实际总 Token</dt>
                    <dd>44,220</dd>
                  </div>
                  <div>
                    <dt>开发耗时</dt>
                    <dd>51 min</dd>
                  </div>
                  <div>
                    <dt>工具调用 / 返工</dt>
                    <dd>18 / 2</dd>
                  </div>
                  <div>
                    <dt>质量检查 / 人工验收</dt>
                    <dd>通过 / 通过</dd>
                  </div>
                </dl>
              </article>
              <article class="winner">
                <header>
                  <span>EXPERIMENT</span>
                  <h2>按需加载</h2>
                  <b>推荐策略</b>
                </header>
                <dl>
                  <div>
                    <dt>上下文文件</dt>
                    <dd>17 个</dd>
                  </div>
                  <div>
                    <dt>输入 Token</dt>
                    <dd>20,100</dd>
                  </div>
                  <div>
                    <dt>输出 Token</dt>
                    <dd>7,180</dd>
                  </div>
                  <div>
                    <dt>实际总 Token</dt>
                    <dd>27,280</dd>
                  </div>
                  <div>
                    <dt>开发耗时</dt>
                    <dd>43 min</dd>
                  </div>
                  <div>
                    <dt>工具调用 / 返工</dt>
                    <dd>16 / 1</dd>
                  </div>
                  <div>
                    <dt>质量检查 / 人工验收</dt>
                    <dd>通过 / 通过</dd>
                  </div>
                </dl>
              </article>
            </div>
            <div class="experiment-result">
              <div><span>实际 Token 节省量</span><strong>16,940</strong></div>
              <div><span>实际模型 Token 节省率</span><strong>38.3%</strong></div>
              <p>
                <b>实验结论：</b>在质量检查与人工验收均通过的前提下，按需加载减少了 38.3% 的实际模型
                Token，并缩短约 15.7% 的开发耗时，策略有效。
              </p>
            </div>
          </template>
        </ElTabPane>
      </ElTabs>
    </div>

    <ElDialog
      :model-value="Boolean(selectedFile)"
      title="上下文文件详情"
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
          <dt>加载原因</dt>
          <dd>{{ selectedFile.reason }}</dd>
        </div>
        <div>
          <dt>读取范围</dt>
          <dd>{{ selectedFile.range }}</dd>
        </div>
      </dl></ElDialog
    >
    <ElDialog
      :model-value="Boolean(selectedTask)"
      title="任务协作时间轴"
      width="620"
      @update:model-value="closeTaskDialog"
      ><div v-if="selectedTask" class="timeline">
        <div>
          <i class="human"></i><span>人工 · 需求输入</span>
          <p>明确任务目标、边界与验收标准。</p>
        </div>
        <div>
          <i class="ai"></i><span>AI · 分析与开发</span>
          <p>按需读取上下文，完成 {{ selectedTask.name }}。</p>
        </div>
        <div>
          <i class="tool"></i><span>工具 · 自动化验证</span>
          <p>{{ selectedTask.tools }} 次工具调用，质量检查{{ selectedTask.quality }}。</p>
        </div>
        <div>
          <i class="human"></i><span>人工 · 验收</span>
          <p>验收结果：{{ selectedTask.acceptance }}。</p>
        </div>
      </div></ElDialog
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
.strategy-badge {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  border: 1px solid #ccebdc;
  border-radius: 10px;
  background: #f0fdf7;
}
.strategy-badge i {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #10b981;
}
.strategy-badge b {
  color: #059669;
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
  width: 170px;
}
.filter-bar > span {
  margin-left: auto;
  color: #94a3b8;
  font-size: 13px;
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
.stats-grid article > span,
.stats-grid article > small {
  display: block;
  color: #7b8799;
}
.stats-grid strong {
  display: block;
  margin: 10px 0 8px;
  color: #172033;
  font-size: 28px;
}
.stats-grid .highlight {
  border-color: #bde8d3;
  background: #f1fcf7;
}
.stats-grid .highlight strong {
  color: #059669;
}
.compact strong {
  font-size: 24px;
}
.chart-grid {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 16px;
}
.chart-card {
  min-height: 290px;
  padding: 20px;
  border: 1px solid #e5eaf2;
  border-radius: 12px;
}
.chart-card header {
  display: flex;
  justify-content: space-between;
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
.legend {
  display: flex;
  gap: 18px;
  color: #64748b;
  font-size: 12px;
}
.legend span::before {
  content: '';
  display: inline-block;
  width: 8px;
  height: 8px;
  margin-right: 6px;
  border-radius: 50%;
}
.legend .full::before {
  background: #94a3b8;
}
.legend .demand::before {
  background: #2563eb;
}
.trend-card svg {
  width: 100%;
  height: 220px;
}
.grid-lines path {
  stroke: #e9edf4;
  stroke-width: 1;
}
.full-line,
.demand-line {
  fill: none;
  stroke-width: 3;
}
.full-line {
  stroke: #94a3b8;
}
.demand-line {
  stroke: #2563eb;
}
.trend-card circle {
  fill: #2563eb;
}
.trend-card text {
  fill: #94a3b8;
  font-size: 11px;
}
.donut-wrap {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 28px;
  height: 220px;
}
.donut {
  --loaded: 180deg;
  width: 138px;
  height: 138px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: conic-gradient(#2563eb var(--loaded), #e5eaf2 0);
}
.donut::before {
  content: '';
  grid-area: 1/1;
  width: 92px;
  height: 92px;
  border-radius: 50%;
  background: white;
}
.donut > div {
  z-index: 1;
  grid-area: 1/1;
  text-align: center;
}
.donut strong,
.donut span {
  display: block;
}
.donut strong {
  font-size: 22px;
}
.donut span {
  color: #94a3b8;
  font-size: 12px;
}
.donut-wrap ul {
  padding: 0;
  list-style: none;
}
.donut-wrap li {
  margin: 14px 0;
  color: #64748b;
}
.donut-wrap li i {
  display: inline-block;
  width: 8px;
  height: 8px;
  margin-right: 8px;
  border-radius: 50%;
  background: #d8dee8;
}
.donut-wrap li i.loaded {
  background: #2563eb;
}
.donut-wrap li b {
  display: block;
  margin-left: 20px;
  color: #1e293b;
}
.bar-list {
  margin-top: 24px;
}
.bar-list > div {
  display: grid;
  grid-template-columns: 80px 1fr 70px;
  align-items: center;
  gap: 10px;
  margin: 15px 0;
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
}
.insight-card > strong {
  display: block;
  margin: 25px 0 10px;
  color: #059669;
  font-size: 26px;
}
.insight-card > p {
  color: #64748b;
  line-height: 1.7;
}
.insight-card > div {
  display: flex;
  justify-content: space-between;
  padding: 10px 0;
  border-top: 1px solid #edf1f6;
  color: #64748b;
}
.comparison {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
  margin: 4px 0 24px;
  padding: 20px;
  border-radius: 12px;
  background: #f7f9fc;
}
.comparison > div {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 10px;
}
.comparison i {
  grid-column: 1/-1;
  height: 10px;
  border-radius: 6px;
  background: #2563eb;
}
.comparison > div:first-child i {
  background: #94a3b8;
}
.experiment-note {
  margin: 18px 0;
  padding: 12px;
  text-align: center;
  border-radius: 8px;
  color: #526174;
  background: #f4f7fb;
}
.experiment-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}
.experiment-grid article {
  border: 1px solid #dfe6ef;
  border-radius: 14px;
  overflow: hidden;
}
.experiment-grid header {
  position: relative;
  padding: 20px;
  background: #f6f8fb;
}
.experiment-grid header span {
  color: #94a3b8;
  font: 700 11px/1 monospace;
  letter-spacing: 0.12em;
}
.experiment-grid header h2 {
  margin: 8px 0 0;
}
.experiment-grid header b {
  position: absolute;
  right: 18px;
  top: 22px;
  color: #059669;
}
.experiment-grid .winner {
  border-color: #65cda1;
}
.experiment-grid .winner header {
  background: #effcf6;
}
.experiment-grid dl {
  margin: 0;
  padding: 10px 22px;
}
.experiment-grid dl div,
.detail-list div {
  display: flex;
  justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid #edf1f6;
}
.experiment-grid dt,
.detail-list dt {
  color: #7b8799;
}
.experiment-grid dd,
.detail-list dd {
  margin: 0;
  font-weight: 700;
}
.experiment-result {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
  margin-top: 20px;
  padding: 22px;
  border-radius: 12px;
  background: #172033;
  color: white;
}
.experiment-result span,
.experiment-result strong {
  display: block;
}
.experiment-result span {
  color: #9ba7b8;
}
.experiment-result strong {
  margin-top: 6px;
  font-size: 25px;
  color: #67e8b1;
}
.experiment-result p {
  grid-column: 1/-1;
  margin: 0;
  padding-top: 16px;
  border-top: 1px solid #ffffff1f;
  line-height: 1.7;
}
.detail-list {
  margin: 0;
}
.timeline {
  padding-left: 18px;
}
.timeline > div {
  position: relative;
  padding: 0 0 26px 28px;
  border-left: 2px solid #e2e8f0;
}
.timeline i {
  position: absolute;
  left: -7px;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: #2563eb;
}
.timeline i.human {
  background: #0ea5e9;
}
.timeline i.tool {
  background: #10b981;
}
.timeline span {
  font-weight: 700;
}
.timeline p {
  margin: 6px 0;
  color: #64748b;
}
.el-table {
  margin-top: 16px;
}
@media (max-width: 900px) {
  .stats-grid,
  .chart-grid,
  .experiment-grid {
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
  .chart-grid,
  .experiment-grid {
    grid-template-columns: 1fr;
  }
  .filter-bar {
    align-items: stretch;
    flex-direction: column;
  }
  .filter-bar .el-select {
    width: 100%;
  }
  .filter-bar > span {
    margin-left: 0;
  }
  .experiment-result {
    grid-template-columns: 1fr;
  }
  .page-heading h1 {
    font-size: 26px;
  }
}
</style>
