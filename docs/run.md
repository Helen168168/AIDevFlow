下面是完善后的启动文档。后端启动命令已加入 `jaeger`，并补上了 Jaeger 的访问地址和单独排查命令。

# AIDevFlow 本地启动

## 1. 启动后端和 Jaeger

打开 Docker Desktop，等 Docker 引擎启动。在第一个 PowerShell 终端执行：

```powershell
Set-Location 'D:\AIDevFlow\backend'
$env:DOCKER_MAP_POSTGRES_PORT = '15432'
docker compose up -d fba_server jaeger
docker compose ps -a
```

确认 `fba_postgres`、`fba_server` 和 `jaeger` 的状态为 `Up`。首次启动时，Docker 可能需要下载镜像。

- **后端 API 文档**：[http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs)
- **Jaeger 链路追踪**：[http://127.0.0.1:16686](http://127.0.0.1:16686)

如果要在终端验证后端，执行下面的命令，预期返回 `200`：

```powershell
(Invoke-WebRequest -Uri 'http://127.0.0.1:8001/docs' -UseBasicParsing).StatusCode
```

如果 Docker Desktop 没有显示 Jaeger，在同一个目录运行：

```powershell
docker compose config --services
docker compose ps -a jaeger
docker compose logs --tail 100 jaeger
```

第一条命令应列出 `jaeger`。如果 Jaeger 页面能打开但没有链路，先请求一次已接入追踪的业务接口，再在 Jaeger 页面选择对应服务并查询。

## 2. 启动前端

在第二个 PowerShell 终端执行：

```powershell
Set-Location 'D:\AIDevFlow'
pnpm dev
```

打开终端显示的 **Local** 地址，并保持终端运行。Vite 会将 `/api` 请求转发到本机 `8001` 端口。联调真实后端时，确认开发环境没有设置 `VITE_USE_MOCK=true`。

## 3. 测试真实 PR 时启动 Runner

仅在测试真实 PR 工作流时，在第三个 PowerShell 终端执行：

```powershell
Set-Location 'D:\actions-runner'
.\run.cmd
```

看到 `Listening for Jobs` 后保持终端运行。创建或更新一条可信的同仓库 PR，打开对应的 `pull_request` 工作流运行，查看「提交代码审查任务」步骤的日志。

出现 `Code review task ID: ...` 表示 FastAPI 已创建审查任务。审查是否完成，以后端任务状态和报告为准。
