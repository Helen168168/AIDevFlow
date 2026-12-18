# 工程化架构

## 设计目标

通过自动化工具统一代码质量、开发规范及构建流程，减少人工和 AI 的重复检查。

## 工程化能力

| 工具                 | 职责                   |
| -------------------- | ---------------------- |
| pnpm                 | 依赖管理及脚本执行     |
| ESLint               | 代码质量及命名规范检查 |
| Prettier             | 代码格式化及格式检查   |
| TypeScript / vue-tsc | 静态类型检查           |
| Vite                 | 开发服务及项目构建     |
| Git                  | 代码版本管理           |
| Husky                | Git Hooks 管理         |
| Commitlint           | Git 提交信息检查       |
| GitHub Actions       | 远程质量检查及持续集成 |

## 本地质量门禁

代码开发 → Git Commit → pre-commit 检查 → commit-msg 检查 → 提交成功。

检查失败时阻止提交，由开发人员或 AI 分析并修复问题。

## 持续集成

Git Push / Pull Request → GitHub Actions → 安装依赖 → 质量检查 → 项目构建 → 构建结果。

构建产物可通过 Artifacts 统一管理，具体配置以 CI.yml 为准。

## 工程管理原则

- package.json 统一管理工程命令及包管理器版本。
- pnpm-lock.yaml 管理依赖锁定结果。
- ESLint 规则以实际配置文件为准。
- Prettier 规则以实际配置文件为准。
- Git Hooks 及 CI 复用项目已有工程命令。
- 常规开发按需进行局部检查，避免重复执行全量检查。
- 不允许通过跳过检查或降低规则要求掩盖实际问题。
