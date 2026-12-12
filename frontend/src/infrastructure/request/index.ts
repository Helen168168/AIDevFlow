import axios, { type AxiosRequestConfig } from 'axios'
import { ElMessage } from 'element-plus'
import { getToken } from '@/infrastructure/token'
import type { ApiResponse } from '@/types/api'
import { refreshToken, type RetryRequestConfig } from './refreshToken'

const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: Number(import.meta.env.VITE_REQUEST_TIMEOUT),
  withCredentials: true,
  headers: { 'Content-Type': 'application/json;charset=utf-8' },
})

// 请求拦截器：默认携带 Token；接口设置 notNeedToken: true 时不携带。
service.interceptors.request.use((config) => {
  const token = getToken()
  if (token && !config.notNeedToken) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截器：统一解析后端的 code、msg、data，业务代码最终只拿到 data。
service.interceptors.response.use(
  async (response) => {
    const { code, msg, data } = response.data as ApiResponse<unknown>
    const config = response.config as RetryRequestConfig
    if (code === 200) {
      // 保留 AxiosResponse 外壳以符合 Axios 类型，request() 最后再取出这里的 data。
      response.data = data
      return response
    }

    const cannotRefresh = (config.notNeedToken ?? false) || config.url?.includes('auth/refresh')

    // 普通业务请求返回 401 时刷新；登录和刷新接口本身不重复刷新。
    if (code === 401 && !cannotRefresh) {
      return refreshToken(config, service)
    }

    if (code === 404) {
      ElMessage.error(msg ?? '请求的资源不存在')
    } else if (code === 500) {
      ElMessage.error(msg ?? '服务器异常')
    } else {
      ElMessage.warning(msg ?? '请求处理失败')
    }

    return Promise.reject(new Error(msg ?? '请求处理失败'))
  },
  async (error: unknown) => {
    if (!axios.isAxiosError(error)) {
      return Promise.reject(error)
    }

    const config = error.config as RetryRequestConfig | undefined
    const responseData = error.response?.data as Partial<ApiResponse<unknown>> | undefined
    const status = error.response?.status
    const code = responseData?.code ?? status
    const cannotRefresh =
      !config || (config.notNeedToken ?? false) || config.url?.includes('auth/refresh')

    // Axios 会将 HTTP 401 直接交给错误分支，因此 Token 刷新必须在这里触发。
    if (code === 401 && !cannotRefresh) {
      return refreshToken(config, service)
    }

    let message = '请求失败，请稍后重试'
    if (error.code === 'ECONNABORTED') {
      message = '系统接口请求超时'
    } else if (error.message === 'Network Error') {
      message = '后端接口连接异常'
    } else if (code === 401) {
      message = responseData?.msg ?? '登录状态已失效，请重新登录'
    } else if (code === 404) {
      message = responseData?.msg ?? '请求的资源不存在'
    } else if (code === 500) {
      message = responseData?.msg ?? '服务器异常'
    } else if (responseData?.msg) {
      message = responseData.msg
    }
    ElMessage.error(message)
    return Promise.reject(error)
  },
)

/**
 * 业务 API 的统一请求函数。
 * 响应拦截器已经剥离 code/msg，调用方 Promise 得到的就是后端 data。
 */
export default function request<T = unknown>(config: AxiosRequestConfig): Promise<T> {
  return service.request<ApiResponse<T>>(config).then((response) => response.data as T)
}
