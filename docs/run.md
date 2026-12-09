# AIDevFlow 本地启动

## 1. 启动后端

打开 Docker Desktop，等 Docker 启动完成。在第一个终端执行：

```powershell
Set-Location D:\AIDevFlow\backend
$env:DOCKER_MAP_POSTGRES_PORT = '15432'
docker compose up -d fba_server
docker compose ps -a
```

确认 `fba_postgres` 和 `fba_server` 显示 `Up`，再验证接口：

```powershell
(Invoke-WebRequest -Uri 'http://127.0.0.1:8001/docs' -UseBasicParsing).StatusCode
```

## 2. 启动前端

在第二个终端执行：

```powershell
Set-Location D:\AIDevFlow
pnpm dev
```

打开终端显示的 Local 地址并保持终端运行。Vite 将 `/api` 转发到本机 `8001`。联调真实后端时，确认开发环境没有启用 `VITE_USE_MOCK=true`。

## 3. 测试真实 PR 时启动 Runner

在第三个终端执行：

```powershell
Set-Location D:\actions-runner
.\run.cmd
```

看到 `Listening for Jobs` 后保持终端运行。创建或更新一条可信的同仓库 PR，打开对应的 `pull_request` 运行，查看「提交代码审查任务」日志。出现 `Code review task ID: ...` 表示 FastAPI 已创建任务。审查是否完成，以后端任务状态和报告为准。
