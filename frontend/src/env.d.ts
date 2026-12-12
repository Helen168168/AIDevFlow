/// <reference types="vite/client" />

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
