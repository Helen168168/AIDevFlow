# Axios 封装规范

## 1. 文件职责

```text
src/api/*.ts                              # 业务接口定义
src/api/common.ts                         # 刷新 Token 等公共接口
src/infrastructure/request/index.ts       # Axios 实例、拦截器、响应解析
src/infrastructure/request/refreshToken.ts # Token 刷新与请求重放
src/infrastructure/request/loginRedirect.ts # 登录失效跳转
src/infrastructure/token/index.ts         # Token 存取
src/types/api.ts                          # 通用响应类型
```

## 2. 环境配置

Axios 直接读取环境变量：

```ts
const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: Number(import.meta.env.VITE_REQUEST_TIMEOUT),
})
```

## 3. 统一响应

后端统一返回：

```ts
interface ApiResponse<T> {
  code: number
  msg: string
  data: T
}
```

- `200`：返回 `data`
- `401`：刷新 Token 后重放请求
- `404`：资源不存在
- `500`：服务器异常

调用方直接获取业务数据：

```ts
const result = await userPages(query)
console.log(result.records)
```

不要再读取 `response.data.data`。

## 4. API 写法

POST、PUT、PATCH 使用 `data`：

```ts
export function userPages(query: UserPageQuery) {
  return request<PageResult<UserCustomer>>({
    url: 'system/userCustomer/pages',
    method: 'post',
    data: query,
  })
}
```

GET 使用 `params`：

```ts
export function userCustomerSelectList(params: Query) {
  return request<UserCustomer[]>({
    url: 'system/userCustomer/select/list',
    method: 'get',
    params,
  })
}
```

所有接口默认携带 Token。不需要 Token 时设置：

```ts
return request({
  url: 'auth/login',
  method: 'post',
  data,
  notNeedToken: true,
})
```

## 5. Token 刷新

前端保存一个 Token：

```ts
getToken()
setToken(token)
removeToken()
```

刷新流程：

```text
业务请求返回 401  → 携带当前 Token 请求 auth/refresh  → 保存新 Token → 更新原请求 Authorization  → 使用同一个 service 重放原请求
```

要求：

- 不创建第二个 Axios 实例。
- 并发 401 只刷新一次。
- 原请求最多重试一次。
- 刷新失败后清除 Token，并通过 Vue Router 跳转登录页。

## 6. 禁止事项

- 不在业务页面直接使用 Axios。
- 不在每个 API 中重复处理后端返回的 code/msg/data，在axios的基础封装页面统一处理。
- 不把具体业务接口写进request/index.ts。
