# Code Review 本地调试

本地调试直接复用 `CreateCodeReviewTaskParam`、`CodeReviewAgentService` 和 LangGraph，不需要启动 FastAPI、Celery、Redis或数据库。默认使用 Mock 模式，不调用模型，也不会向 GitHub 写入评论、Check 或 Review。

所有命令均在 `backend` 目录执行。

## 输入方式

```powershell
# 当前工作区相对 HEAD 的 Diff
python -m backend.app.code_review.debug local --base HEAD

# 暂存区 Diff
python -m backend.app.code_review.debug local --staged

# 历史 PR；GH_TOKEN 从环境变量或 backend/backend/.env 提供
python -m backend.app.code_review.debug pr --repository owner/repository --pull-request 123

# 脱敏 JSON 样本
python -m backend.app.code_review.debug json `
  --file backend/app/code_review/tests/fixtures/failures/sanitized_model_failure.json

# 与 CI 相同的环境变量输入
python -m backend.app.code_review.debug ci
```

本地 Diff 不包含未跟踪文件。需要审查新文件时先将文件加入暂存区，再使用 `--staged`。所有 Git 命令均为只读操作。

## 调试阶段

`--stage` 支持：

- `acquire`：只检查 Diff 输入。
- `analyze`：执行文件分类、Diff 拆分和 Token 估算。
- `prompt`：输出首个批次的 System Prompt 和 User Prompt，不调用模型。
- `agent`：执行完整 LangGraph，默认值。

真实模型必须显式启用：

```powershell
python -m backend.app.code_review.debug json `
  --file backend/app/code_review/tests/fixtures/failures/sanitized_model_failure.json `
  --mode openai
```

此时必须配置 `OPENAI_API_KEY`。Mock 模式会运行完整 Graph、Diff 分批、结果校验和质量门禁，但跳过模型费用。

## 失败样本

使用 `--save-sample <name>` 显式保存脱敏样本：

```powershell
python -m backend.app.code_review.debug local --base HEAD --save-sample model_timeout
```

样本写入 `backend/app/code_review/tests/fixtures/failures/`，并执行以下处理：

- 替换仓库、PR、SHA 和提交信息。
- 删除 CI 详情 URL。
- 遮盖常见密码、Token、API Key、Authorization、私钥和邮箱。
- 再次通过 `CreateCodeReviewTaskParam` 校验。

自动脱敏无法识别所有业务秘密。提交样本前必须人工检查 Diff；禁止保存未经脱敏的原始请求或 Token。

## VS Code

打开仓库根目录后，`.vscode/launch.json` 提供：

- Local Diff Mock
- Historical PR Mock
- JSON Fixture Mock/OpenAI
- Prompt Only
- Agent Tests

建议断点位置：`acquire_changes`、`analyze_changes`、`review_changes`、`_review_batch`、`build_review_prompt`、`validate_review_result` 和 `evaluate_quality_gate`。

## 测试

```powershell
python -m pytest --confcutdir=backend/app/code_review/tests backend/app/code_review/tests -q
```

`--confcutdir` 避免独立模块测试加载完整 FastAPI 和插件运行时。
