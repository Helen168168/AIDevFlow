/// <reference types="vite/client" />

declare module 'virtual:token-analysis-data' {
  const data: {
    generatedAt: string
    source: string
    importedCount: number
    duplicateCount: number
    calls: Array<{
      id: string
      providerCallId: string
      projectId: string
      projectName: string
      taskId: string | null
      taskName: string | null
      memberId: string | null
      memberName: string | null
      model: string
      inputTokens: number | null
      outputTokens: number | null
      cachedInputTokens: number | null
      cacheIncludedInInput: boolean | null
      strategy: 'full' | 'on-demand' | null
      experimentId: string | null
      retryOf: string | null
      durationSeconds: number | null
      createdAt: string
    }>
    files: Array<{
      name: string
      path: string
      type: string
      tokens: number | null
      loaded: boolean
      reason: string
      reads: number
      range: string | null
    }>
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
