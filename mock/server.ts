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
      permissions: ['system:personnel:query'],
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

const personnel = [
  ['张晨', '内容运营部', '内容编辑', 'zhangchen@example.com'],
  ['李璇', '增长策略部', '增长运营', 'lixuan@example.com'],
  ['王涛', '产品研发部', '前端工程师', 'wangtao@example.com'],
  ['陈欣', '产品研发部', '后端工程师', 'chenxin@example.com'],
  ['赵敏', '数据分析部', '数据分析师', 'zhaomin@example.com'],
  ['孙悦', '品牌市场部', '品牌经理', 'sunyue@example.com'],
  ['周宇', '内容运营部', '视频运营', 'zhouyu@example.com'],
  ['吴桐', '客户成功部', '客户顾问', 'wutong@example.com'],
  ['郑凯', '增长策略部', '投放专员', 'zhengkai@example.com'],
  ['林雪', '人力行政部', '招聘专员', 'linxue@example.com'],
  ['何清', '产品研发部', '测试工程师', 'heqing@example.com'],
  ['郭宁', '数据分析部', '数据工程师', 'guoning@example.com'],
].map(([name, department, role, email], index) => ({
  id: index + 1,
  name,
  department,
  role,
  email,
  status: index === 7 ? 'disabled' : 'enabled',
}))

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
      key: 'personnel',
      title: '人员管理',
      path: '/personnel',
      component: 'personnel/personnelView',
      roles: ['admin', 'operator'],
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

        if (url === '/api/system/personnel/pages' && request.method === 'POST') {
          if (!['admin', 'operator'].includes(account.user.roles[0])) {
            return fail(response, 401, '当前角色无人员管理权限')
          }
          const body = await readBody(request)
          const keyword = String(body.keyword ?? '')
            .trim()
            .toLowerCase()
          const pageNum = Number(body.pageNum ?? 1)
          const pageSize = Number(body.pageSize ?? 10)
          const filtered = personnel.filter((item) =>
            [item.name, item.department, item.role].some((text) =>
              text.toLowerCase().includes(keyword),
            ),
          )
          const start = (pageNum - 1) * pageSize
          return success(response, {
            records: filtered.slice(start, start + pageSize),
            total: filtered.length,
          })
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
