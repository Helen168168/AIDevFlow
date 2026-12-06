# 路由使用说明

## 1. 路由怎么工作

系统启动时只有登录、401、404 页面。

用户登录后，前端向后端获取当前用户能访问的页面，再把这些页面注册到 Vue Router。

```text
打开系统
  → 检查是否有 Token
  → 没有 Token：进入登录页
  → 有 Token：请求后端路由
  → 注册动态路由
  → 进入目标页面
```

## 2. 文件分别做什么

```text
router/index.ts       创建 Vue Router
router/routes.ts      配置固定路由和前端权限路由
router/dynamic.ts     把后端数据转换成 Vue 路由
permission/index.ts   判断是否登录，控制页面跳转
stores/permission.ts  获取、保存、注册和清理动态路由
api/menu.ts           请求后端路由接口
```

一般新增页面时，只需要修改 `router/routes.ts` 或让后端返回新路由，不需要修改其他文件。

## 3. 后端返回页面路由

后端接口：

```http
GET auth/routes
```

返回的 `data` 示例：

```json
[
  {
    "path": "/business-a",
    "name": "business-a",

    "component": "businessA/dashboardView",

    "title": "AI + 人协同框架"
  }
]
```

其中：

- `path`：浏览器访问地址。
- `name`：路由唯一名称，不能重复。
- `component`：Vue 页面文件位置。
- `title`：页面和菜单标题。

组件对应关系：

```text

后端返回：businessA/dashboardView
实际文件：src/views/businessA/dashboardView.vue

```

`component` 不要包含 `src/views/` 和 `.vue`。

## 4. 新增普通菜单页面

第一步，在 `src/views` 下创建页面：

```text
src/views/user/UserList.vue
```

第二步，让后端路由接口返回：

```json
{
  "path": "/user/list",
  "name": "user-list",
  "component": "user/UserList",
  "title": "用户列表"
}
```

前端会自动找到并注册这个页面，不需要手动修改 Router。

## 5. 新增隐藏页面

详情、编辑等不显示在菜单里的页面，添加到 `router/routes.ts` 的 `dynamicRoutes`：

```ts
export const dynamicRoutes: RouteRecordRaw[] = [
  {
    path: '/user/detail/:id',
    name: 'user-detail',
    component: () => import('@/views/user/UserDetail.vue'),
    meta: {
      title: '用户详情',
      hidden: true,
      activeMenu: '/user/list',
      permissions: ['system:user:query'],
    },
  },
]
```

权限规则：

- `permissions`：拥有其中任意权限即可访问。
- `roles`：拥有其中任意角色即可访问。
- `*:*:*`：拥有全部权限。
- `admin`：超级管理员。

不需要权限控制时，不配置 `permissions` 和 `roles`。

## 6. 公共页面

不登录也能访问的页面，需要完成两步。

第一步，添加到 `router/routes.ts` 的 `constantRoutes`：

```ts
{
  path: '/register',
  name: 'register',
  component: () => import('@/views/register/RegisterView.vue'),
  meta: { public: true, title: '注册' },
}
```

第二步，添加到 `permission/index.ts` 的白名单：

```ts
const whiteList = ['/login', '/register']
```

## 7. 登录和退出

未登录访问业务页面时，会跳转登录页并保存原地址：

```text
/login?redirect=/user/list
```

登录成功后会返回原页面。

退出登录时系统会：

1. 删除 Token。
2. 删除之前注册的动态路由。
3. 清空权限数据。
4. 跳转登录页。

这样重新登录其他账号时，不会保留上一个账号的权限。

## 8. 注意事项

- 路由 `name` 不能重复。
- 后端 `component` 必须与真实 Vue 文件路径一致。
- 普通菜单页面由后端返回。
- 详情、编辑等隐藏页面放在 `dynamicRoutes`。
- 公共页面要同时配置静态路由和白名单。
- 不要在业务页面中直接调用 `router.addRoute()`。
