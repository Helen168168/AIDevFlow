## 包管理规范

- 项目统一使用 pnpm 管理依赖。
- 禁止使用 npm 和 yarn 安装依赖。
- 使用 pnpm add 安装生产依赖。
- 使用 pnpm add -D 安装开发依赖。
- 使用 pnpm exec 执行本地工具。
- 统一维护 pnpm-lock.yaml。
- 禁止生成 package-lock.json 和 yarn.lock。
- 不得擅自升级或替换项目依赖。

## 工程质量检查

开发完成后，根据任务范围执行：

# ESLint 检查

pnpm lint

# ESLint 自动修复

pnpm exec eslint . --fix

# Prettier 格式检查

pnpm format:check

# Prettier 格式化

pnpm format

# TypeScript 类型检查

pnpm exec vue-tsc --noEmit

# 项目构建

pnpm build
