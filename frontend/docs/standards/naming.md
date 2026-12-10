# 项目命名规范

## 文件及目录

| 类型         | 命名方式         | 示例              |
| ------------ | ---------------- | ----------------- |
| 公共组件     | PascalCase       | CommonForm.vue    |
| 业务组件     | camelCase        | articleCard.vue   |
| 业务页面     | camelCase        | dashboardView.vue |
| 应用级组件   | camelCase        | appShell.vue      |
| 根应用组件   | PascalCase       | App.vue           |
| JS / TS 文件 | camelCase        | requestClient.ts  |
| Composable   | use + PascalCase | useAudioPlayer.ts |
| 样式文件     | kebab-case       | common-form.scss  |
| 目录         | camelCase        | tokenAnalytics    |

## TypeScript 命名

| 类型       | 命名方式   | 示例            |
| ---------- | ---------- | --------------- |
| 变量       | camelCase  | userName        |
| 普通 const | camelCase  | userInfo        |
| 固定常量   | UPPER_CASE | MAX_RETRY_COUNT |
| 函数       | camelCase  | getUserInfo     |
| 类         | PascalCase | RequestClient   |
| 接口       | PascalCase | UserInfo        |
| 类型       | PascalCase | FormField       |
| 枚举       | PascalCase | UserStatus      |
| 泛型       | PascalCase | TData           |

## Vue 命名

- 组件内部名称：PascalCase。
- 模板组件名称：PascalCase。
- Props 定义：camelCase。
- 模板 Props：kebab-case。
- 自定义事件：kebab-case。
- 组件内部名称与文件名称保持语义一致，允许规定的大小写差异。

## 样式命名

- CSS 类名采用 BEM 命名方式。
- SCSS 变量采用 camelCase。

## 执行原则

可自动检查的命名规则由 ESLint 负责执行。

具体规则以项目实际 ESLint 配置为准。

文档与配置发生冲突时，应确认预期规范并同步修正，不得擅自降低检查要求。

仅修改文件名大小写时，应确保 Git 正确记录重命名结果。
