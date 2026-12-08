<script setup lang="ts">
import { nextTick, onMounted, ref } from 'vue'
import { ElButton } from 'element-plus'

import AppShell from '@/components/appShell/AppShell.vue'

const boardRef = ref<SVGSVGElement>()
const isDownloading = ref(false)

const diagramStyles = `
  text{font-family:Inter,'Microsoft YaHei',sans-serif}
  .title{font-size:30px;font-weight:800;fill:#10294b}
  .subtitle{font-size:12px;font-weight:500;fill:#58708e;letter-spacing:2px}
  .layer-title{font-size:15px;font-weight:750;fill:#132b49}
  .layer-copy{font-size:11px;font-weight:500;fill:#607590}
  .card-title{font-size:13px;font-weight:700;fill:#18314f}
  .card-copy{font-size:11px;font-weight:500;fill:#526b88}
  .flow{font-size:11px;font-weight:700;fill:#347fc4}
`

onMounted(async () => {
  await nextTick()
  await globalThis.document.fonts?.ready
})

function downloadPng(): void {
  const svg = boardRef.value
  if (!svg) {
    return
  }

  isDownloading.value = true
  const exported = svg.cloneNode(true) as SVGSVGElement
  const style = globalThis.document.createElementNS('http://www.w3.org/2000/svg', 'style')
  style.textContent = diagramStyles
  exported.querySelector('defs')?.append(style)
  const blob = new Blob([new XMLSerializer().serializeToString(exported)], {
    type: 'image/svg+xml;charset=utf-8',
  })
  const url = URL.createObjectURL(blob)
  const image = new globalThis.Image()
  image.onload = () => {
    const canvas = globalThis.document.createElement('canvas')
    canvas.width = 2800
    canvas.height = 2160
    canvas.getContext('2d')?.drawImage(image, 0, 0, canvas.width, canvas.height)
    URL.revokeObjectURL(url)
    canvas.toBlob((png) => {
      if (png) {
        const link = globalThis.document.createElement('a')
        link.download = 'aidevflow-backend-architecture.png'
        link.href = URL.createObjectURL(png)
        link.click()
        globalThis.setTimeout(() => URL.revokeObjectURL(link.href), 1000)
      }
      isDownloading.value = false
    }, 'image/png')
  }
  image.onerror = () => {
    URL.revokeObjectURL(url)
    isDownloading.value = false
  }
  image.src = url
}
</script>

<template>
  <AppShell full-bleed>
    <main class="architecture-page">
      <div class="board-wrap">
        <svg
          ref="boardRef"
          class="architecture-board"
          viewBox="0 0 1400 1080"
          role="img"
          aria-label="AIDevFlow 后端系统架构图"
        >
          <defs>
            <linearGradient id="backend-page-bg" x1="0" y1="0" x2="1" y2="1">
              <stop stop-color="#f8fbff" />
              <stop offset="1" stop-color="#eef7ff" />
            </linearGradient>
            <linearGradient id="backend-blue" x1="0" x2="1">
              <stop stop-color="#eaf4ff" />
              <stop offset="1" stop-color="#f9fcff" />
            </linearGradient>
            <linearGradient id="backend-green" x1="0" x2="1">
              <stop stop-color="#e9faf4" />
              <stop offset="1" stop-color="#fbfefd" />
            </linearGradient>
            <linearGradient id="backend-purple" x1="0" x2="1">
              <stop stop-color="#f1edff" />
              <stop offset="1" stop-color="#fcfbff" />
            </linearGradient>
            <filter id="backend-shadow" x="-20%" y="-30%" width="140%" height="160%">
              <feDropShadow
                dx="0"
                dy="5"
                stdDeviation="8"
                flood-color="#2d75b8"
                flood-opacity=".12"
              />
            </filter>
            <marker
              id="backend-arrow"
              markerWidth="8"
              markerHeight="8"
              refX="7"
              refY="4"
              orient="auto"
            >
              <path d="M0 0L8 4L0 8Z" fill="#5b9ddd" />
            </marker>
          </defs>

          <rect width="1400" height="1080" rx="26" fill="url(#backend-page-bg)" />
          <path d="M395 80H505M895 80H1005" stroke="#81bfff" stroke-width="2" />
          <text x="700" y="55" text-anchor="middle" class="title">AIDevFlow 后端系统架构图</text>
          <text x="700" y="88" text-anchor="middle" class="subtitle">
            FASTAPI × 分层架构 × 异步任务 × 可观测性
          </text>

          <g>
            <rect
              x="35"
              y="120"
              width="1330"
              height="105"
              rx="18"
              fill="url(#backend-blue)"
              stroke="#8cc3fa"
            />
            <text x="75" y="151" class="layer-title">接入层</text>
            <text x="75" y="174" class="layer-copy">统一承接客户端与外部系统流量</text>
            <g filter="url(#backend-shadow)">
              <rect x="315" y="143" width="190" height="58" rx="11" fill="#fff" stroke="#63a9ef" />
              <text x="410" y="168" text-anchor="middle" class="card-title">Web / 管理端</text>
              <text x="410" y="188" text-anchor="middle" class="card-copy">REST API · OpenAPI</text>
              <rect x="605" y="143" width="190" height="58" rx="11" fill="#fff" stroke="#63a9ef" />
              <text x="700" y="168" text-anchor="middle" class="card-title">实时通信</text>
              <text x="700" y="188" text-anchor="middle" class="card-copy">
                Socket.IO · WebSocket
              </text>
              <rect x="895" y="143" width="190" height="58" rx="11" fill="#fff" stroke="#63a9ef" />
              <text x="990" y="168" text-anchor="middle" class="card-title">静态资源</text>
              <text x="990" y="188" text-anchor="middle" class="card-copy">
                Upload · Static Files
              </text>
            </g>
          </g>

          <path
            d="M700 225V252"
            stroke="#5b9ddd"
            stroke-width="2"
            marker-end="url(#backend-arrow)"
          />
          <g>
            <rect
              x="35"
              y="260"
              width="1330"
              height="130"
              rx="18"
              fill="url(#backend-green)"
              stroke="#72c9a5"
            />
            <text x="75" y="292" class="layer-title">应用治理层</text>
            <text x="75" y="315" class="layer-copy">请求上下文、安全、审计与韧性能力</text>
            <g filter="url(#backend-shadow)">
              <rect x="285" y="288" width="158" height="72" rx="11" fill="#fff" stroke="#67b999" />
              <text x="364" y="316" text-anchor="middle" class="card-title">请求上下文</text>
              <text x="364" y="339" text-anchor="middle" class="card-copy">Trace ID · State</text>
              <rect x="465" y="288" width="158" height="72" rx="11" fill="#fff" stroke="#67b999" />
              <text x="544" y="316" text-anchor="middle" class="card-title">认证与授权</text>
              <text x="544" y="339" text-anchor="middle" class="card-copy">JWT · RBAC</text>
              <rect x="645" y="288" width="158" height="72" rx="11" fill="#fff" stroke="#67b999" />
              <text x="724" y="316" text-anchor="middle" class="card-title">访问治理</text>
              <text x="724" y="339" text-anchor="middle" class="card-copy">CORS · 限流 · 缓存</text>
              <rect x="825" y="288" width="158" height="72" rx="11" fill="#fff" stroke="#67b999" />
              <text x="904" y="316" text-anchor="middle" class="card-title">国际化</text>
              <text x="904" y="339" text-anchor="middle" class="card-copy">I18n · 时区</text>
              <rect x="1005" y="288" width="158" height="72" rx="11" fill="#fff" stroke="#67b999" />
              <text x="1084" y="316" text-anchor="middle" class="card-title">日志与异常</text>
              <text x="1084" y="339" text-anchor="middle" class="card-copy">审计 · 统一响应</text>
            </g>
          </g>

          <path
            d="M700 390V417"
            stroke="#5b9ddd"
            stroke-width="2"
            marker-end="url(#backend-arrow)"
          />
          <g>
            <rect
              x="35"
              y="425"
              width="1330"
              height="270"
              rx="18"
              fill="url(#backend-blue)"
              stroke="#8cc3fa"
            />
            <text x="75" y="458" class="layer-title">业务分层</text>
            <text x="75" y="481" class="layer-copy">按领域组织，职责单向下沉</text>

            <g filter="url(#backend-shadow)">
              <rect x="260" y="455" width="930" height="56" rx="11" fill="#fff" stroke="#63a9ef" />
              <text x="300" y="489" class="card-title">API</text>
              <text x="450" y="489" class="card-copy">
                路由编排 · 参数校验 · 依赖注入 · 响应转换
              </text>
              <rect x="260" y="528" width="930" height="56" rx="11" fill="#fff" stroke="#63a9ef" />
              <text x="300" y="562" class="card-title">Schema</text>
              <text x="450" y="562" class="card-copy">
                Pydantic 输入输出模型 · 类型约束 · 数据序列化
              </text>
              <rect x="260" y="601" width="930" height="56" rx="11" fill="#fff" stroke="#63a9ef" />
              <text x="300" y="635" class="card-title">Service</text>
              <text x="450" y="635" class="card-copy">
                认证 · 用户角色 · 数据权限 · 领域规则与事务编排
              </text>
            </g>
            <text x="1220" y="491" class="flow">Admin</text>
            <text x="1220" y="540" class="flow">Task</text>
            <text x="1220" y="589" class="flow">Plugin</text>
            <path
              d="M725 511V527M725 584V600"
              stroke="#5b9ddd"
              stroke-width="2"
              marker-end="url(#backend-arrow)"
            />
          </g>

          <path
            d="M700 695V722"
            stroke="#5b9ddd"
            stroke-width="2"
            marker-end="url(#backend-arrow)"
          />
          <g>
            <rect
              x="35"
              y="730"
              width="1330"
              height="145"
              rx="18"
              fill="url(#backend-purple)"
              stroke="#ab9bea"
            />
            <text x="75" y="763" class="layer-title">数据与异步层</text>
            <text x="75" y="786" class="layer-copy">持久化、缓存、队列与定时调度</text>
            <g filter="url(#backend-shadow)">
              <rect x="275" y="760" width="190" height="78" rx="11" fill="#fff" stroke="#9f8ce1" />
              <text x="370" y="790" text-anchor="middle" class="card-title">CRUD / Model</text>
              <text x="370" y="814" text-anchor="middle" class="card-copy">
                SQLAlchemy · Alembic
              </text>
              <rect x="505" y="760" width="190" height="78" rx="11" fill="#fff" stroke="#9f8ce1" />
              <text x="600" y="790" text-anchor="middle" class="card-title">PostgreSQL</text>
              <text x="600" y="814" text-anchor="middle" class="card-copy">
                连接池 · 事务 · 迁移
              </text>
              <rect x="735" y="760" width="190" height="78" rx="11" fill="#fff" stroke="#9f8ce1" />
              <text x="830" y="790" text-anchor="middle" class="card-title">Redis</text>
              <text x="830" y="814" text-anchor="middle" class="card-copy">
                缓存 · 限流 · 分布式锁
              </text>
              <rect x="965" y="760" width="190" height="78" rx="11" fill="#fff" stroke="#9f8ce1" />
              <text x="1060" y="790" text-anchor="middle" class="card-title">Celery</text>
              <text x="1060" y="814" text-anchor="middle" class="card-copy">
                Worker · Beat · Flower
              </text>
            </g>
          </g>

          <path
            d="M700 875V902"
            stroke="#5b9ddd"
            stroke-width="2"
            marker-end="url(#backend-arrow)"
          />
          <g>
            <rect
              x="35"
              y="910"
              width="1330"
              height="125"
              rx="18"
              fill="url(#backend-green)"
              stroke="#72c9a5"
            />
            <text x="75" y="943" class="layer-title">运行与可观测层</text>
            <text x="75" y="966" class="layer-copy">部署、指标、链路与运行保障</text>
            <g filter="url(#backend-shadow)">
              <rect x="300" y="937" width="210" height="68" rx="11" fill="#fff" stroke="#67b999" />
              <text x="405" y="965" text-anchor="middle" class="card-title">Docker · Nginx</text>
              <text x="405" y="988" text-anchor="middle" class="card-copy">
                Supervisor · 多进程托管
              </text>
              <rect x="595" y="937" width="210" height="68" rx="11" fill="#fff" stroke="#67b999" />
              <text x="700" y="965" text-anchor="middle" class="card-title">OpenTelemetry</text>
              <text x="700" y="988" text-anchor="middle" class="card-copy">
                Trace · Metrics · Context
              </text>
              <rect x="890" y="937" width="210" height="68" rx="11" fill="#fff" stroke="#67b999" />
              <text x="995" y="965" text-anchor="middle" class="card-title">Grafana Stack</text>
              <text x="995" y="988" text-anchor="middle" class="card-copy">
                Prometheus · Tempo · Alloy
              </text>
            </g>
          </g>
        </svg>
      </div>
      <div class="download-bar">
        <div><strong>后端架构全景</strong><span>基于当前 FastAPI 工程结构整理</span></div>
        <ElButton type="primary" :loading="isDownloading" @click="downloadPng"
          >下载高清 PNG</ElButton
        >
      </div>
    </main>
  </AppShell>
</template>

<style scoped lang="scss">
.architecture-page {
  min-height: 100vh;
  padding: 28px;
  background: #eaf1f8;
}
.board-wrap {
  max-width: 1400px;
  margin: 0 auto;
  overflow: auto;
  border-radius: 26px;
  box-shadow: 0 18px 55px rgb(35 82 125 / 14%);
}
.architecture-board {
  display: block;
  width: 100%;
  min-width: 960px;
  height: auto;
}
.architecture-board :deep(text) {
  font-family: Inter, 'Microsoft YaHei', sans-serif;
}
.title {
  font-size: 30px;
  font-weight: 800;
  fill: #10294b;
}
.subtitle {
  font-size: 12px;
  font-weight: 500;
  fill: #58708e;
  letter-spacing: 2px;
}
.layer-title {
  font-size: 15px;
  font-weight: 750;
  fill: #132b49;
}
.layer-copy {
  font-size: 11px;
  font-weight: 500;
  fill: #607590;
}
.card-title {
  font-size: 13px;
  font-weight: 700;
  fill: #18314f;
}
.card-copy {
  font-size: 11px;
  font-weight: 500;
  fill: #526b88;
}
.flow {
  font-size: 11px;
  font-weight: 700;
  fill: #347fc4;
}
.download-bar {
  max-width: 1400px;
  margin: 18px auto 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 18px 22px;
  border: 1px solid #dce6f1;
  border-radius: 16px;
  background: rgb(255 255 255 / 92%);
}
.download-bar strong,
.download-bar span {
  display: block;
}
.download-bar strong {
  color: #18314f;
}
.download-bar span {
  margin-top: 4px;
  color: #718096;
  font-size: 13px;
}
@media (max-width: 820px) {
  .architecture-page {
    padding: 16px;
  }
  .download-bar {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>
