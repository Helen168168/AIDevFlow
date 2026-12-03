import 'axios'

declare module 'axios' {
  interface AxiosRequestConfig {
    /** 设置为 true 时不携带 Token；不设置时默认携带。 */
    notNeedToken?: boolean
  }
}
