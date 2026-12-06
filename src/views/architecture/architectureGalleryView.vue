<script setup lang="ts">
import { nextTick, onMounted, ref } from 'vue'

import AppShell from '@/components/appShell/AppShell.vue'

const isDownloading = ref(false)
const boardRef = ref<SVGSVGElement>()

const diagramStyles = `
  .title{font:800 30px Inter,'Microsoft YaHei',sans-serif;fill:#10294b}
  .subtitle{font:500 12px Inter,'Microsoft YaHei',sans-serif;fill:#58708e;letter-spacing:2px}
  .layer-title{font:750 14px Inter,'Microsoft YaHei',sans-serif;fill:#132b49;text-anchor:middle}
  .layer-copy{font:500 12px Inter,'Microsoft YaHei',sans-serif;fill:#405571;text-anchor:middle}
  .box-title{font:700 12px Inter,'Microsoft YaHei',sans-serif;fill:#18314f}
  .box-copy{font:500 12px Inter,'Microsoft YaHei',sans-serif;fill:#526b88}
  .num{font:800 12px Inter,sans-serif;fill:#fff}
  .icon{display:none}
  .tiny{font:600 12px Inter,'Microsoft YaHei',sans-serif;fill:#526b88}
  .principle{font:700 12px Inter,'Microsoft YaHei',sans-serif;fill:#18314f}
`

const findContainerRect = (text: SVGTextElement) => {
  let container = text.parentElement
  while (container && container !== boardRef.value) {
    const rect = Array.from(container.children).find(
      (child) => child.tagName.toLowerCase() === 'rect',
    )
    if (rect instanceof globalThis.SVGRectElement) {
      return rect
    }
    container = container.parentElement
  }
  return undefined
}

const centerTextInCard = (text: SVGTextElement) => {
  const parent = text.parentElement
  if (!parent) {
    return
  }
  const directRects = Array.from(parent.children).filter(
    (child): child is SVGRectElement => child instanceof globalThis.SVGRectElement,
  )
  if (directRects.length !== 1) {
    return
  }
  const rect = directRects[0]
  const rectWidth = rect.width.baseVal.value
  if (rectWidth > 260) {
    return
  }
  text.setAttribute('x', String(rect.x.baseVal.value + rectWidth / 2))
  text.setAttribute('text-anchor', 'middle')
}

const fitSvgText = async () => {
  await nextTick()
  await globalThis.document.fonts?.ready

  boardRef.value?.querySelectorAll<SVGTextElement>('text').forEach((text) => {
    centerTextInCard(text)
    const rect = findContainerRect(text)
    if (!rect) {
      return
    }

    const baseSize = Number.parseFloat(
      text.dataset.baseFontSize ?? globalThis.getComputedStyle(text).fontSize,
    )
    if (!Number.isFinite(baseSize)) {
      return
    }
    text.dataset.baseFontSize = String(baseSize)
    text.style.fontSize = `${baseSize}px`

    const rectX = rect.x.baseVal.value
    const rectWidth = rect.width.baseVal.value
    const textX = text.x.baseVal[0]?.value ?? rectX
    const anchor = text.getAttribute('text-anchor') ?? 'start'
    const horizontalPadding = 16
    let maxWidth = rectX + rectWidth - textX - horizontalPadding
    if (anchor === 'middle') {
      maxWidth = rectWidth - horizontalPadding * 2
    } else if (anchor === 'end') {
      maxWidth = textX - rectX - horizontalPadding
    }
    const explicitMaxWidth = Number.parseFloat(text.dataset.maxWidth ?? '')
    if (Number.isFinite(explicitMaxWidth)) {
      maxWidth = Math.min(maxWidth, explicitMaxWidth)
    }

    if (maxWidth <= 0) {
      return
    }

    let fontSize = baseSize
    while (text.getComputedTextLength() > maxWidth && fontSize > 11) {
      fontSize -= 0.5
      text.style.fontSize = `${fontSize}px`
    }
  })
}

onMounted(() => {
  void fitSvgText()
})

const downloadPng = () => {
  const svg = boardRef.value
  if (!svg) {
    return
  }
  isDownloading.value = true
  const exportSvg = svg.cloneNode(true) as SVGSVGElement
  const style = globalThis.document.createElementNS('http://www.w3.org/2000/svg', 'style')
  style.textContent = diagramStyles
  exportSvg.querySelector('defs')?.append(style)
  const blob = new Blob([new XMLSerializer().serializeToString(exportSvg)], {
    type: 'image/svg+xml;charset=utf-8',
  })
  const url = URL.createObjectURL(blob)
  const image = new globalThis.Image()
  image.onload = () => {
    const canvas = globalThis.document.createElement('canvas')
    canvas.width = 2800
    canvas.height = 2080
    canvas.getContext('2d')?.drawImage(image, 0, 0, canvas.width, canvas.height)
    URL.revokeObjectURL(url)
    canvas.toBlob((pngBlob) => {
      if (pngBlob) {
        const link = globalThis.document.createElement('a')
        link.download = 'aidevflow-system-architecture.png'
        link.href = URL.createObjectURL(pngBlob)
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
      <header class="page-bar">
        <div class="brand"><span>AF</span><b>AIDevFlow</b></div>
        <div class="bar-copy">SYSTEM BLUEPRINT · 2026</div>
        <button type="button" :disabled="isDownloading" @click="downloadPng">
          {{ isDownloading ? '正在生成…' : '下载高清 PNG' }}
        </button>
      </header>

      <section class="page-intro">
        <div>
          <p>HUMAN × AI × ENGINEERING</p>
          <h1>整体系统架构图</h1>
        </div>
        <span>从人工决策、AI 协作，到工程质量与持续集成的完整开发闭环。</span>
      </section>

      <div class="board-wrap">
        <svg
          ref="boardRef"
          class="architecture-board"
          viewBox="0 0 1400 1040"
          role="img"
          aria-label="AIDevFlow 整体系统架构图"
        >
          <defs>
            <linearGradient id="page-bg" x1="0" y1="0" x2="1" y2="1">
              <stop stop-color="#f8fbff" />
              <stop offset="1" stop-color="#eef7ff" />
            </linearGradient>
            <linearGradient id="blue-layer">
              <stop stop-color="#edf6ff" />
              <stop offset="1" stop-color="#fbfdff" />
            </linearGradient>
            <linearGradient id="green-layer">
              <stop stop-color="#eefbf7" />
              <stop offset="1" stop-color="#fbfefd" />
            </linearGradient>
            <linearGradient id="blue-band">
              <stop stop-color="#d9ecff" />
              <stop offset="1" stop-color="#eff7ff" />
            </linearGradient>
            <linearGradient id="green-band">
              <stop stop-color="#d9f7e8" />
              <stop offset="1" stop-color="#effbf5" />
            </linearGradient>
            <filter id="shadow" x="-20%" y="-20%" width="140%" height="140%">
              <feDropShadow
                dx="0"
                dy="5"
                stdDeviation="8"
                flood-color="#2d75b8"
                flood-opacity=".12"
              />
            </filter>
            <marker
              id="arrow-blue"
              markerWidth="10"
              markerHeight="10"
              refX="8"
              refY="5"
              orient="auto"
            >
              <path d="M0 0L10 5L0 10Z" fill="#2f8ee5" />
            </marker>
            <marker
              id="arrow-thin"
              markerWidth="7"
              markerHeight="7"
              refX="8"
              refY="5"
              orient="auto"
              viewBox="0 0 10 10"
            >
              <path d="M1 1L9 5L1 9Z" fill="#2f8ee5" />
            </marker>
          </defs>
          <rect width="1400" height="1040" rx="26" fill="url(#page-bg)" />
          <path d="M420 80H510M890 80H980" stroke="#81bfff" stroke-width="2" />
          <text x="700" y="55" text-anchor="middle" class="title">AIDevFlow 整体系统架构图</text>
          <text x="700" y="88" text-anchor="middle" class="subtitle">
            前端架构 × 工程自动化 × AI 人机协作
          </text>

          <g>
            <rect
              x="24"
              y="120"
              width="1090"
              height="110"
              rx="18"
              fill="url(#blue-layer)"
              stroke="#8cc3fa"
            />
            <circle cx="56" cy="150" r="17" fill="#4b97e8" />
            <text x="56" y="157" text-anchor="middle" class="num">1</text>
            <text x="88" y="154" class="icon" fill="#3787da">♟</text>
            <text x="150" y="154" class="layer-title">人工决策层</text>
            <text x="150" y="184" class="layer-copy">负责目标、边界与关键方案</text>
            <text x="150" y="207" class="layer-copy">最终验收与经验沉淀</text>
            <path d="M280 142V207" stroke="#8cc3fa" />
          </g>
          <g filter="url(#shadow)">
            <g>
              <rect x="315" y="150" width="140" height="52" rx="10" fill="white" stroke="#63a9ef" />
              <text x="340" y="182" class="icon" fill="#2587dd">◎</text>
              <text x="371" y="182" class="box-title">需求定义</text>
            </g>
            <g>
              <rect x="475" y="150" width="140" height="52" rx="10" fill="white" stroke="#63a9ef" />
              <text x="500" y="182" class="icon" fill="#2587dd">▣</text>
              <text x="531" y="182" class="box-title">UI / 原型确认</text>
            </g>
            <g>
              <rect x="635" y="150" width="140" height="52" rx="10" fill="white" stroke="#63a9ef" />
              <text x="660" y="182" class="icon" fill="#2587dd">≋</text>
              <text x="691" y="182" class="box-title">架构决策</text>
            </g>
            <g>
              <rect x="795" y="150" width="140" height="52" rx="10" fill="white" stroke="#63a9ef" />
              <text x="820" y="182" class="icon" fill="#2587dd">☑</text>
              <text x="851" y="182" class="box-title">功能验收</text>
            </g>
            <g>
              <rect x="955" y="150" width="140" height="52" rx="10" fill="white" stroke="#63a9ef" />
              <text x="980" y="182" class="icon" fill="#2587dd">□</text>
              <text x="1011" y="182" class="box-title">经验复盘</text>
            </g>
          </g>
          <path
            d="M570 235V255"
            stroke="#2f8ee5"
            stroke-width="1.5"
            marker-end="url(#arrow-thin)"
          />

          <g>
            <rect
              x="24"
              y="260"
              width="1090"
              height="125"
              rx="18"
              fill="url(#green-layer)"
              stroke="#83cfb8"
            />
            <circle cx="56" cy="291" r="17" fill="#42ad89" />
            <text x="56" y="298" text-anchor="middle" class="num">2</text>
            <text x="88" y="296" class="icon" fill="#1d9d75">▣</text>
            <text x="150" y="296" class="layer-title">AI 协作层</text>
            <text x="150" y="326" class="layer-copy">按需加载上下文，</text>
            <text x="150" y="349" class="layer-copy">减少 Token 消耗</text>
            <path d="M270 280V360" stroke="#83cfb8" />
          </g>
          <g>
            <g>
              <rect x="292" y="290" width="115" height="65" rx="10" fill="white" stroke="#41ad89" />
              <text x="350" y="315" text-anchor="middle" class="icon" fill="#169667">▤</text>
              <text x="350" y="327" text-anchor="middle" class="box-title">AGENTS.md</text>
            </g>
            <g>
              <rect x="425" y="290" width="115" height="65" rx="10" fill="white" stroke="#41ad89" />
              <text x="482" y="315" text-anchor="middle" class="icon" fill="#169667">◉</text>
              <text x="482" y="327" text-anchor="middle" class="box-title">上下文管理</text>
            </g>
            <g>
              <rect x="558" y="290" width="115" height="65" rx="10" fill="white" stroke="#41ad89" />
              <text x="615" y="315" text-anchor="middle" class="icon" fill="#169667">□</text>
              <text x="615" y="327" text-anchor="middle" class="box-title">开发规范</text>
            </g>
            <g>
              <rect x="691" y="290" width="115" height="65" rx="10" fill="white" stroke="#41ad89" />
              <text x="748" y="315" text-anchor="middle" class="icon" fill="#169667">⌁</text>
              <text x="748" y="327" text-anchor="middle" class="box-title">需求分析</text>
            </g>
            <g>
              <rect x="824" y="290" width="115" height="65" rx="10" fill="white" stroke="#41ad89" />
              <text x="881" y="315" text-anchor="middle" class="icon" fill="#169667">
                &lt;/&gt;
              </text>
              <text x="881" y="327" text-anchor="middle" class="box-title">AI 研发</text>
            </g>
            <g>
              <rect x="957" y="290" width="135" height="65" rx="10" fill="white" stroke="#41ad89" />
              <text x="1024" y="315" text-anchor="middle" class="icon" fill="#169667">≋</text>
              <text x="1024" y="327" text-anchor="middle" class="box-title">Token 分析</text>
            </g>
          </g>
          <g fill="#218f70" font-size="23">
            <text x="412" y="330">›</text>
            <text x="545" y="330">›</text>
            <text x="678" y="330">›</text>
            <text x="811" y="330">›</text>
            <text x="944" y="330">›</text>
          </g>
          <path
            d="M570 390V410"
            stroke="#2f8ee5"
            stroke-width="1.5"
            marker-end="url(#arrow-thin)"
          />

          <g>
            <rect
              x="24"
              y="415"
              width="1090"
              height="225"
              rx="18"
              fill="url(#blue-layer)"
              stroke="#8cc3fa"
            />
            <circle cx="56" cy="448" r="17" fill="#4b97e8" />
            <text x="56" y="455" text-anchor="middle" class="num">3</text>
            <text x="88" y="453" class="icon" fill="#2587dd">≋</text>
            <text x="150" y="453" class="layer-title" data-max-width="230">前端系统核心架构</text>
          </g>
          <g>
            <rect
              x="305"
              y="440"
              width="780"
              height="28"
              rx="7"
              fill="url(#blue-band)"
              stroke="#9fcaf4"
            />
            <text x="430" y="458" class="box-title" text-anchor="middle">业务应用层</text>
            <text x="805" y="458" class="box-copy" text-anchor="middle">
              views / pages / 业务流程
            </text>
            <rect
              x="305"
              y="472"
              width="780"
              height="28"
              rx="7"
              fill="url(#blue-band)"
              stroke="#9fcaf4"
            />
            <text x="430" y="490" class="box-title" text-anchor="middle">业务组件层</text>
            <text x="805" y="490" class="box-copy" text-anchor="middle">业务组件 / 页面模块</text>
            <rect
              x="305"
              y="504"
              width="780"
              height="28"
              rx="7"
              fill="url(#green-band)"
              stroke="#9fcaf4"
            />
            <text x="430" y="522" class="box-title" text-anchor="middle">公共组件层</text>
            <text x="805" y="522" class="box-copy" text-anchor="middle">
              CommonForm / CommonTable / CommonDialog
            </text>
            <rect
              x="305"
              y="536"
              width="780"
              height="28"
              rx="7"
              fill="url(#green-band)"
              stroke="#9fcaf4"
            />
            <text x="430" y="554" class="box-title" text-anchor="middle">应用能力层</text>
            <text x="805" y="554" class="box-copy" text-anchor="middle">
              router / store / permission / composables
            </text>
            <rect
              x="305"
              y="568"
              width="780"
              height="28"
              rx="7"
              fill="url(#green-band)"
              stroke="#9fcaf4"
            />
            <text x="430" y="586" class="box-title" text-anchor="middle">基础设施层</text>
            <text x="805" y="586" class="box-copy" text-anchor="middle">
              request / auth / utils / config / log
            </text>
            <rect
              x="305"
              y="600"
              width="780"
              height="28"
              rx="7"
              fill="url(#blue-band)"
              stroke="#9fcaf4"
            />
            <text x="430" y="618" class="box-title" text-anchor="middle">平台能力层</text>
            <text x="805" y="618" class="box-copy" text-anchor="middle">
              Vue3 / TypeScript / Vite / Element Plus / Browser Runtime
            </text>
          </g>
          <g transform="translate(90 500)" filter="url(#shadow)">
            <path d="M20 10L143 22L134 111L8 94Z" fill="#397bb8" />
            <path d="M31 20L132 31L125 94L20 81Z" fill="#eaf5ff" />
            <text x="76" y="55" text-anchor="middle" class="box-title">AIDevFlow</text>
            <text x="76" y="82" text-anchor="middle" class="icon" fill="#2d75b8">&lt;/&gt;</text>
            <path d="M-4 103L145 116L174 135L22 126Z" fill="#75b5e9" />
            <path d="M22 126H174L145 139H-4Z" fill="#4a97d7" />
          </g>
          <path
            d="M570 645V665"
            stroke="#2f8ee5"
            stroke-width="1.5"
            marker-end="url(#arrow-thin)"
          />

          <g>
            <rect
              x="24"
              y="670"
              width="1090"
              height="145"
              rx="18"
              fill="url(#green-layer)"
              stroke="#83cfb8"
            />
            <circle cx="56" cy="703" r="17" fill="#42ad89" />
            <text x="56" y="710" text-anchor="middle" class="num">4</text>
            <text x="88" y="708" class="icon" fill="#2587dd">⚙</text>
            <text x="150" y="708" class="layer-title" data-max-width="180">
              工程自动化与质量检查
            </text>
            <text x="150" y="742" class="layer-copy">确定性检查交给工具自动执行</text>
            <path d="M290 690V790" stroke="#83cfb8" />
          </g>
          <g>
            <g>
              <rect x="320" y="695" width="100" height="65" rx="10" fill="white" stroke="#70aef0" />
              <text x="370" y="720" text-anchor="middle" class="icon" fill="#297ed3">☷</text>
              <text x="370" y="732" text-anchor="middle" class="box-title">ESLint</text>
            </g>
            <g>
              <rect x="430" y="695" width="100" height="65" rx="10" fill="white" stroke="#70aef0" />
              <text x="480" y="720" text-anchor="middle" class="icon" fill="#764fc6">✦</text>
              <text x="480" y="732" text-anchor="middle" class="box-title">Prettier</text>
            </g>
            <g>
              <rect x="540" y="695" width="120" height="65" rx="10" fill="white" stroke="#70aef0" />
              <text x="600" y="720" text-anchor="middle" class="icon" fill="#297ed3">TS</text>
              <text x="600" y="732" text-anchor="middle" class="box-title">TypeScript</text>
            </g>
            <g>
              <rect x="670" y="695" width="100" height="65" rx="10" fill="white" stroke="#70aef0" />
              <text x="720" y="720" text-anchor="middle" class="icon" fill="#297ed3">&gt;_</text>
              <text x="720" y="732" text-anchor="middle" class="box-title">pnpm</text>
            </g>
            <g>
              <rect x="780" y="695" width="100" height="65" rx="10" fill="white" stroke="#70aef0" />
              <text x="830" y="720" text-anchor="middle" class="icon" fill="#297ed3">⌂</text>
              <text x="830" y="732" text-anchor="middle" class="box-title">Build</text>
            </g>
            <g>
              <rect x="890" y="695" width="125" height="65" rx="10" fill="white" stroke="#70aef0" />
              <text x="952" y="720" text-anchor="middle" class="icon" fill="#297ed3">♙</text>
              <text x="952" y="732" text-anchor="middle" class="box-title">命名规范</text>
            </g>
            <g>
              <rect
                x="1025"
                y="695"
                width="75"
                height="100"
                rx="10"
                fill="#f3fcf6"
                stroke="#48b778"
              />
              <text x="1062" y="730" text-anchor="middle" class="icon" fill="#20a05d">♢</text>
              <text x="1062" y="741" text-anchor="middle" class="box-title">本地</text>
              <text x="1062" y="760" text-anchor="middle" class="box-title">质量门禁</text>
            </g>
            <rect x="320" y="772" width="695" height="25" rx="7" fill="#dbeafa" />
            <text x="667" y="790" text-anchor="middle" class="tiny">
              Git Hooks + Husky + Commitlint
            </text>
          </g>
          <path
            d="M570 820V840"
            stroke="#2f8ee5"
            stroke-width="1.5"
            marker-end="url(#arrow-thin)"
          />

          <g>
            <rect
              x="24"
              y="845"
              width="1090"
              height="105"
              rx="18"
              fill="url(#blue-layer)"
              stroke="#8cc3fa"
            />
            <circle cx="56" cy="879" r="17" fill="#42ad89" />
            <text x="56" y="886" text-anchor="middle" class="num">5</text>
            <text x="88" y="884" class="icon" fill="#2587dd">☁</text>
            <text x="150" y="884" class="layer-title">远程持续集成（CI）</text>
          </g>
          <g>
            <g>
              <rect x="315" y="867" width="125" height="58" rx="10" fill="white" stroke="#70aef0" />
              <text x="377" y="891" text-anchor="middle" class="icon" fill="#297ed3">⌘</text>
              <text x="377" y="900" text-anchor="middle" class="box-title">Commit / Push</text>
            </g>
            <g>
              <rect x="463" y="867" width="125" height="58" rx="10" fill="white" stroke="#70aef0" />
              <text x="525" y="891" text-anchor="middle" class="icon" fill="#297ed3">◉</text>
              <text x="525" y="900" text-anchor="middle" class="box-title">GitHub Actions</text>
            </g>
            <g>
              <rect x="611" y="867" width="125" height="58" rx="10" fill="white" stroke="#70aef0" />
              <text x="673" y="891" text-anchor="middle" class="icon" fill="#20a05d">♢</text>
              <text x="673" y="900" text-anchor="middle" class="box-title">远程质量检查</text>
            </g>
            <g>
              <rect x="759" y="867" width="125" height="58" rx="10" fill="white" stroke="#70aef0" />
              <text x="821" y="891" text-anchor="middle" class="icon" fill="#297ed3">⚙</text>
              <text x="821" y="900" text-anchor="middle" class="box-title">自动化构建</text>
            </g>
            <g>
              <rect x="907" y="867" width="125" height="58" rx="10" fill="white" stroke="#70aef0" />
              <text x="969" y="891" text-anchor="middle" class="icon" fill="#297ed3">◇</text>
              <text x="969" y="900" text-anchor="middle" class="box-title">Artifacts 归档</text>
            </g>
          </g>
          <g fill="#2f8ee5" font-size="24">
            <text x="445" y="903">›</text>
            <text x="593" y="903">›</text>
            <text x="741" y="903">›</text>
            <text x="889" y="903">›</text>
          </g>

          <rect
            x="1135"
            y="120"
            width="240"
            height="830"
            rx="18"
            fill="white"
            stroke="#5ca4e9"
            filter="url(#shadow)"
          />
          <path d="M1135 138Q1135 120 1153 120H1357Q1375 120 1375 138V190H1135Z" fill="#2d77bd" />
          <text x="1167" y="165" class="icon" fill="white">⟳</text>
          <text x="1255" y="165" class="layer-title" fill="white">协作闭环</text>
          <g>
            <g>
              <rect
                x="1162"
                y="220"
                width="186"
                height="84"
                rx="12"
                fill="#f8fbff"
                stroke="#5ca4e9"
              />
              <text x="1255" y="251" text-anchor="middle" class="icon" fill="#2587dd">▤</text>
              <text x="1255" y="266" text-anchor="middle" class="box-title">人工提出需求</text>
            </g>
            <g>
              <rect
                x="1162"
                y="347"
                width="186"
                height="84"
                rx="12"
                fill="#f8fbff"
                stroke="#5ca4e9"
              />
              <text x="1255" y="378" text-anchor="middle" class="icon" fill="#159565">
                &lt;/&gt;
              </text>
              <text x="1255" y="393" text-anchor="middle" class="box-title">AI 设计与开发</text>
            </g>
            <g>
              <rect
                x="1162"
                y="474"
                width="186"
                height="84"
                rx="12"
                fill="#f8fbff"
                stroke="#5ca4e9"
              />
              <text x="1255" y="505" text-anchor="middle" class="icon" fill="#159565">♢</text>
              <text x="1255" y="520" text-anchor="middle" class="box-title">自动化验证</text>
            </g>
            <g>
              <rect
                x="1162"
                y="601"
                width="186"
                height="84"
                rx="12"
                fill="#f8fbff"
                stroke="#5ca4e9"
              />
              <text x="1255" y="632" text-anchor="middle" class="icon" fill="#2587dd">♙</text>
              <text x="1255" y="647" text-anchor="middle" class="box-title">人工验收</text>
            </g>
            <g>
              <rect
                x="1162"
                y="728"
                width="186"
                height="84"
                rx="12"
                fill="#f8fbff"
                stroke="#5ca4e9"
              />
              <text x="1255" y="759" text-anchor="middle" class="icon" fill="#2587dd">●</text>
              <text x="1255" y="774" text-anchor="middle" class="box-title">知识沉淀</text>
            </g>
          </g>
          <g stroke="#2f8ee5" stroke-width="1.5" marker-end="url(#arrow-thin)">
            <path d="M1255 309V342" />
            <path d="M1255 436V469" />
            <path d="M1255 563V596" />
            <path d="M1255 690V723" />
          </g>
          <path d="M1353 770H1362V262H1353" fill="none" stroke="#25b66b" stroke-width="1.5" />

          <rect x="24" y="970" width="1351" height="50" rx="12" fill="white" stroke="#8cc3fa" />
          <text x="52" y="1002" class="icon" fill="#2587dd">⚑</text>
          <text x="120" y="1002" class="layer-title">核心原则</text>
          <path d="M210 982V1009" stroke="#8cc3fa" />
          <g>
            <text x="252" y="1001" class="icon" fill="#2587dd">♙</text>
            <text x="326" y="1002" class="principle" text-anchor="middle">人工负责决策</text>
          </g>
          <g>
            <text x="475" y="1001" class="icon" fill="#2587dd">▣</text>
            <text x="559" y="1002" class="principle" text-anchor="middle">AI 负责智能任务</text>
          </g>
          <g>
            <text x="720" y="1001" class="icon" fill="#2587dd">⚙</text>
            <text x="792" y="1002" class="principle" text-anchor="middle">工具负责确定性检查</text>
          </g>
          <g>
            <text x="1005" y="1001" class="icon" fill="#2587dd">≋</text>
            <text x="1025" y="1002" class="principle" text-anchor="middle">真实业务驱动演进</text>
          </g>
          <g>
            <text x="1248" y="1001" class="icon" fill="#21a760">♥</text>
            <text x="1258" y="1002" class="principle" text-anchor="middle">先实践再沉淀</text>
          </g>
        </svg>
      </div>
      <footer>所有模块、层级与交付链路汇聚于一张可下载的系统蓝图。</footer>
    </main>
  </AppShell>
</template>

<style scoped>
.architecture-page {
  min-height: 100vh;
  padding: 0 4vw 3rem;
  background: #07101d;
  color: #f8fafc;
}
.page-bar {
  height: 78px;
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  border-bottom: 1px solid #213047;
}
.brand {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  font-size: 0.95rem;
  letter-spacing: 0.08em;
}
.brand span {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  background: #2f8ee5;
  font-weight: 900;
}
.bar-copy {
  color: #607089;
  font: 700 0.72rem/1 monospace;
  letter-spacing: 0.14em;
}
.page-bar button {
  justify-self: end;
  border: 1px solid #4ba2ef;
  background: #0c1d30;
  color: #8dccff;
  padding: 0.72rem 1rem;
  cursor: pointer;
  font-weight: 700;
}
.page-bar button:hover {
  background: #2f8ee5;
  color: #fff;
}
.page-bar button:disabled {
  opacity: 0.55;
}
.page-intro {
  padding: 3.8rem 0 2.6rem;
  display: flex;
  align-items: end;
  justify-content: space-between;
  gap: 3rem;
}
.page-intro p {
  margin: 0 0 0.85rem;
  color: #4ba2ef;
  font: 700 0.74rem/1 monospace;
  letter-spacing: 0.18em;
}
.page-intro h1 {
  margin: 0;
  font-size: clamp(2.8rem, 5vw, 5.6rem);
  line-height: 0.95;
  letter-spacing: -0.055em;
}
.page-intro > span {
  max-width: 430px;
  color: #8ea0b8;
  line-height: 1.8;
}
.board-wrap {
  overflow: auto;
  border: 1px solid #24364e;
  border-radius: 20px;
  background: #f3f8fd;
  box-shadow: 0 30px 90px #0008;
}
.architecture-board {
  display: block;
  width: 100%;
  min-width: 1000px;
  height: auto;
}
.architecture-board .title {
  font:
    800 30px Inter,
    'Microsoft YaHei',
    sans-serif;
  fill: #10294b;
}
.architecture-board .subtitle {
  font:
    500 12px Inter,
    'Microsoft YaHei',
    sans-serif;
  fill: #58708e;
  letter-spacing: 2px;
}
.architecture-board .layer-title {
  font:
    750 14px Inter,
    'Microsoft YaHei',
    sans-serif;
  fill: #132b49;
  text-anchor: middle;
}
.architecture-board .layer-copy {
  font:
    500 12px Inter,
    'Microsoft YaHei',
    sans-serif;
  fill: #405571;
  text-anchor: middle;
}
.architecture-board .box-title {
  font:
    700 12px Inter,
    'Microsoft YaHei',
    sans-serif;
  fill: #18314f;
}
.architecture-board .box-copy {
  font:
    500 12px Inter,
    'Microsoft YaHei',
    sans-serif;
  fill: #526b88;
}
.architecture-board .num {
  font:
    800 12px Inter,
    sans-serif;
  fill: #fff;
}
.architecture-board .icon {
  display: none;
}
.architecture-board .tiny {
  font:
    600 12px Inter,
    'Microsoft YaHei',
    sans-serif;
  fill: #526b88;
}
.architecture-board .principle {
  font:
    700 12px Inter,
    'Microsoft YaHei',
    sans-serif;
  fill: #18314f;
}
footer {
  padding: 2.5rem 0 0;
  color: #607089;
  text-align: center;
  font-size: 0.82rem;
  letter-spacing: 0.08em;
}
@media (max-width: 720px) {
  .architecture-page {
    padding-inline: 1rem;
  }
  .bar-copy {
    display: none;
  }
  .page-bar {
    grid-template-columns: 1fr auto;
  }
  .page-intro {
    align-items: flex-start;
    flex-direction: column;
    gap: 1.5rem;
  }
  .page-intro > span {
    font-size: 0.9rem;
  }
  .board-wrap {
    border-radius: 12px;
  }
}
</style>
