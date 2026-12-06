/// <reference types="vite/client" />

declare module 'virtual:token-analysis-data' {
  const data: {
    generatedAt: string
    source: string
    tasks: Array<{
      id: number
      name: string
      type: string
      model: string
      input: number
      output: number
      cache: number | null
      duration: number
      tools: number
      rework: null
      quality: '未知'
      acceptance: '未知'
      startedAt: string
    }>
    files: Array<{
      name: string
      path: string
      type: string
      tokens: null
      loaded: boolean
      reason: string
      reads: number
      range: string
      task: string
    }>
    trend: Array<{ label: string; full: number; demand: number }>
  }
  export default data
}

interface ImportMetaEnv {
  /** Python 后端 API 基础地址。 */
  readonly VITE_API_BASE_URL: string
  /** Axios 请求超时时间，单位为毫秒。 */
  readonly VITE_REQUEST_TIMEOUT: string
  /** 是否启用本地演示接口。 */
  readonly VITE_USE_MOCK?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
