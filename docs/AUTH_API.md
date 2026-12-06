# Python 后端接口约定

前端 API 地址由 `VITE_API_BASE_URL` 配置，所有 JSON 接口使用相同响应结构：

```json
{
  "code": 200,
  "msg": "操作成功",
  "data": {}
}
```

状态码约定：

- `200`：成功，前端 `request()` 直接返回 `data`。
- `401`：Token 无效或过期，前端刷新 Token 后重放原请求。
- `404`：请求的接口或资源不存在。
- `500`：服务器异常。

## 登录

`POST auth/login`

请求体：

```json
{
  "username": "admin",
  "password": "password"
}
```

响应体：

```json
{
  "code": 200,
  "msg": "登录成功",
  "data": {
    "token": "jwt-token",
    "user": {
      "id": 1,
      "username": "admin",
      "display_name": "管理员",
      "roles": ["admin"]
    }
  }
}
```

## 刷新 Token

`POST auth/refresh`

刷新接口不需要请求体，但需要携带当前 Token：

```http
Authorization: Bearer <当前Token>
```

响应体：

```json
{
  "code": 200,
  "msg": "刷新成功",
  "data": {
    "token": "new-jwt-token"
  }
}
```

前端只保存一个 Token。刷新成功后新 Token 覆盖旧 Token，并自动重放原业务请求。多个请求同时返回 `401` 时只调用一次刷新接口；刷新失败后清除 Token 并通过 Vue Router 跳转登录页。

## 获取动态路由

`GET auth/routes`

请求头：`Authorization: Bearer <token>`

响应体：

```json
{
  "code": 200,
  "msg": "查询成功",
  "data": [
    {
      "path": "/business-a",
      "name": "business-a",
      "component": "businessA/dashboardView",

      "title": "AI + 人协同框架",
      "icon": "DataAnalysis",
      "hidden": false
    }
  ]
}
```

`component` 必须是前端 `src/router/dynamic.ts` 白名单中登记的组件标识。

## 业务 API 写法

所有接口默认携带 Token。不需要 Token 的接口（例如登录）设置：

```ts
return request({
  url: 'auth/login',
  method: 'post',
  data,
  notNeedToken: true,
})
```

刷新 Token 接口不设置 `notNeedToken`，因此会自动携带当前 Token。

POST 请求参数放在 `data`：

```ts
export function userPages(query) {
  return request({
    url: 'system/userCustomer/pages',
    method: 'post',
    data: query,
  })
}
```

GET 请求参数放在 `params`：

```ts
export function userCustomerSelectList(params) {
  return request({
    url: 'system/userCustomer/select/list',
    method: 'get',
    params,
  })
}
```

调用方拿到的结果已经是响应中的 `data`，不需要再次读取 `response.data.data`。
