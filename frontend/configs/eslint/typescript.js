export default {
  name: 'project/typescript',

  files: ['src/**/*.{ts,tsx,vue}'],

  languageOptions: {
    parserOptions: {
      // 启用 TypeScript 类型感知检查
      projectService: true,

      // 支持 Vue 单文件组件
      extraFileExtensions: ['.vue'],
    },
  },

  rules: {
    // ==========================================
    // 1. 类型安全
    // ==========================================

    // 禁止显式使用 any
    '@typescript-eslint/no-explicit-any': 'error',

    // 禁止不安全的类型赋值
    '@typescript-eslint/no-unsafe-assignment': 'warn',

    // 禁止不安全的函数参数
    '@typescript-eslint/no-unsafe-argument': 'warn',

    // 禁止调用不安全类型
    '@typescript-eslint/no-unsafe-call': 'warn',

    // 禁止访问不安全的成员属性
    '@typescript-eslint/no-unsafe-member-access': 'warn',

    // 禁止返回不安全的类型
    '@typescript-eslint/no-unsafe-return': 'warn',

    // 限制非空断言
    '@typescript-eslint/no-non-null-assertion': 'warn',

    // 禁止不必要的类型断言
    '@typescript-eslint/no-unnecessary-type-assertion': 'warn',

    // ==========================================
    // 2. 类型定义
    // ==========================================

    // 统一使用 import type 导入类型
    '@typescript-eslint/consistent-type-imports': [
      'error',
      {
        prefer: 'type-imports',
        fixStyle: 'separate-type-imports',
      },
    ],

    // 禁止空对象类型
    '@typescript-eslint/no-empty-object-type': 'error',

    // 禁止宽泛的 Function 类型
    '@typescript-eslint/no-unsafe-function-type': 'error',

    // 禁止使用 String、Number 等包装类型
    '@typescript-eslint/no-wrapper-object-types': 'error',

    // ==========================================
    // 3. 变量及参数检查
    // ==========================================

    // 关闭 JS 规则，使用 TS 对应规则
    'no-unused-vars': 'off',

    '@typescript-eslint/no-unused-vars': [
      'error',
      {
        args: 'all',
        argsIgnorePattern: '^_',
        varsIgnorePattern: '^_',
        caughtErrors: 'all',
        caughtErrorsIgnorePattern: '^_',
      },
    ],

    // ==========================================
    // 4. 异步与 Promise
    // ==========================================

    // 禁止未处理的 Promise
    '@typescript-eslint/no-floating-promises': 'error',

    // 禁止在错误的上下文中使用 Promise
    '@typescript-eslint/no-misused-promises': 'error',

    // 禁止对非 Promise-like 对象使用 await
    '@typescript-eslint/await-thenable': 'error',

    // 检查没有必要的 async 函数
    '@typescript-eslint/require-await': 'warn',

    // ==========================================
    // 5. 异常处理
    // ==========================================

    'no-throw-literal': 'off',

    // 只允许抛出 Error 类型
    '@typescript-eslint/only-throw-error': 'error',

    // ==========================================
    // 6. 逻辑安全
    // ==========================================

    // 检查联合类型的 switch 分支是否完整
    '@typescript-eslint/switch-exhaustiveness-check': 'error',

    // 优先使用可选链
    '@typescript-eslint/prefer-optional-chain': 'warn',

    // 优先使用空值合并运算符
    '@typescript-eslint/prefer-nullish-coalescing': 'warn',

    // ==========================================
    // 7. TypeScript 扩展规则
    // ==========================================

    // 避免与 JavaScript 同类规则重复检查
    'dot-notation': 'off',
    '@typescript-eslint/dot-notation': 'warn',

    'consistent-return': 'off',
    '@typescript-eslint/consistent-return': 'warn',
  },
}
