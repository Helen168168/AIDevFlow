import type { IncomingMessage, ServerResponse } from 'node:http'
import type { Plugin } from 'vite'

interface DemoRoute {
  key: string
  title: string
  path: string
  component: string
  roles: string[]
}

const accounts = {
  admin: {
    password: 'admin123',
    token: 'demo-admin-token',
    user: {
      id: 1,
      username: 'admin',
      display_name: '系统管理员',
      roles: ['admin'],
      permissions: ['*:*:*'],
    },
  },
  operator: {
    password: 'operator123',
    token: 'demo-operator-token',
    user: {
      id: 2,
      username: 'operator',
      display_name: '运营人员',
      roles: ['operator'],
      permissions: [],
    },
  },
  viewer: {
    password: 'viewer123',
    token: 'demo-viewer-token',
    user: {
      id: 3,
      username: 'viewer',
      display_name: '访客',
      roles: ['viewer'],
      permissions: [],
    },
  },
} as const

function send(response: ServerResponse, data: unknown): void {
  response.statusCode = 200
  response.setHeader('Content-Type', 'application/json;charset=utf-8')
  response.end(JSON.stringify(data))
}

function success(response: ServerResponse, data: unknown, msg = '操作成功'): void {
  send(response, { code: 200, msg, data })
}

function fail(response: ServerResponse, code: number, msg: string): void {
  send(response, { code, msg, data: null })
}

async function readBody(request: IncomingMessage): Promise<Record<string, unknown>> {
  const chunks: Buffer[] = []
  for await (const chunk of request) chunks.push(Buffer.from(chunk))
  if (!chunks.length) return {}
  return JSON.parse(Buffer.concat(chunks).toString('utf8')) as Record<string, unknown>
}

function getAccount(request: IncomingMessage) {
  const token = request.headers.authorization?.replace(/^Bearer\s+/i, '')
  return Object.values(accounts).find((account) => account.token === token)
}

export function demoApiPlugin(): Plugin {
  let routeConfigs: DemoRoute[] = [
    {
      key: 'dashboard',
      title: '验证工作台',
      path: '/dashboard',
      component: 'businessA/dashboardView',
      roles: ['admin', 'operator', 'viewer'],
    },
    {
      key: 'route-config',
      title: '路由配置',
      path: '/route-config',
      component: 'system/routeConfigView',
      roles: ['admin'],
    },
  ]

  return {
    name: 'demo-api',
    configureServer(server) {
      server.middlewares.use(async (request, response, next) => {
        const url = request.url?.split('?')[0]
        if (!url?.startsWith('/api/')) return next()

        if (url === '/api/auth/login' && request.method === 'POST') {
          const body = await readBody(request)
          const username = String(body.username ?? '') as keyof typeof accounts
          const account = accounts[username]
          if (!account || account.password !== body.password) {
            return fail(response, 401, '用户名或密码错误')
          }
          return success(response, { token: account.token, user: account.user }, '登录成功')
        }

        const account = getAccount(request)
        if (!account) return fail(response, 401, '登录状态已失效')

        if (url === '/api/auth/refresh' && request.method === 'POST') {
          return success(response, { token: account.token }, '刷新成功')
        }

        if (url === '/api/auth/routes' && request.method === 'GET') {
          const role = account.user.roles[0]
          const routes = routeConfigs
            .filter((route) => route.roles.includes(role))
            .map((route) => ({
              path: route.path,
              name: route.key,
              component: route.component,
              title: route.title,
              hidden: false,
            }))
          return success(response, routes)
        }

        if (url === '/api/system/routes/config' && request.method === 'GET') {
          if (account.user.roles[0] !== 'admin') return fail(response, 401, '仅管理员可配置路由')
          return success(response, routeConfigs)
        }

        if (url === '/api/system/routes/config' && request.method === 'PUT') {
          if (account.user.roles[0] !== 'admin') return fail(response, 401, '仅管理员可配置路由')
          const body = await readBody(request)
          if (!Array.isArray(body)) return fail(response, 500, '路由配置格式错误')
          routeConfigs = body as unknown as DemoRoute[]
          return success(response, routeConfigs, '路由权限已更新')
        }

        return fail(response, 404, '接口不存在')
      })
    },
  }
}
