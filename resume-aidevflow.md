# AIDevFlow｜AI 代码审查与 CI 质量门禁

**技术栈**：Python、FastAPI、Celery、LangChain、Vue 3、GitHub Actions

- **本地与 PR 共用审查流程。** 接入 GitHub PR Diff 与本地 Git 暂存区。开发者可在网页读取暂存快照、创建任务并按需派发，在发起 PR 前调试同一套审核规则。
- **实现基于仓库规范的审查 Agent。** 按文件和 Token 预算拆分 Diff，基于 LangChain 实现逐批审核。模型按需检索项目规范，针对目录落位、分层职责和依赖方向输出带代码位置、证据及处理级别的结构化报告。
- **将审核发现接入 CI 质量门禁。** 由 Python 服务合并批次结果、校验报告，并根据阻塞项与未完成审核项决定是否放行构建。本地任务通过 FastAPI 创建、Celery 异步执行，Vue 页面展示批次进度与审查结果。
