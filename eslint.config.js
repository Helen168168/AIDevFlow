import js from '@eslint/js'
import tseslint from 'typescript-eslint'
import pluginVue from 'eslint-plugin-vue'
import vueParser from 'vue-eslint-parser'
import prettier from 'eslint-config-prettier'

// 项目自定义规范
import naming from './configs/eslint/naming.js'
import javascript from './configs/eslint/javascript.js'
import typescript from './configs/eslint/typescript.js'
import vue from './configs/eslint/vue.js'
import security from './configs/eslint/security.js'

export default tseslint.config(
  // ==========================================
  // 1. 忽略目录
  // ==========================================
  {
    ignores: ['dist/**', 'coverage/**', 'node_modules/**'],
  },

  // ==========================================
  // 2. 官方推荐规则
  // ==========================================
  js.configs.recommended,

  ...tseslint.configs.recommended,

  ...pluginVue.configs['flat/recommended'],

  // ==========================================
  // 3. Vue 解析器
  // ==========================================
  {
    files: ['**/*.vue'],

    languageOptions: {
      parser: vueParser,

      parserOptions: {
        parser: tseslint.parser,
        ecmaVersion: 'latest',
        sourceType: 'module',
        extraFileExtensions: ['.vue'],
      },
    },
  },

  // ==========================================
  // 4. 项目自定义规范
  // ==========================================

  // 命名规范
  ...naming,

  // JavaScript 规范
  javascript,

  // TypeScript 规范
  typescript,

  // Vue 组件规范
  vue,
  ...security,

  // ==========================================
  // 5. Prettier 冲突处理
  // ==========================================
  prettier,

  // Prettier 会关闭部分 curly 配置，
  // 在这里明确恢复项目要求的大括号规则
  {
    files: ['src/**/*.{js,jsx,ts,tsx,vue}'],

    rules: {
      curly: ['error', 'all'],
    },
  },
)
