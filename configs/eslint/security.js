import security from 'eslint-plugin-security'

export default [
  {
    name: 'project/security',

    files: ['src/**/*.{js,jsx,ts,tsx,vue}'],

    plugins: {
      security,
    },

    rules: {
      // ==========================================
      // 1. 危险函数及动态代码执行
      // ==========================================

      // 禁止使用 eval()
      'no-eval': 'error',

      // 禁止隐式执行字符串代码
      'no-implied-eval': 'error',

      // 禁止使用 Function 构造器动态执行代码
      'no-new-func': 'error',

      // 禁止 javascript: 类型的 URL
      'no-script-url': 'error',

      // ==========================================
      // 2. DOM 操作与 XSS 安全
      // ==========================================

      'no-restricted-properties': [
        'error',

        // 禁止 document.write
        {
          object: 'document',
          property: 'write',
          message: '禁止使用 document.write，存在安全风险',
        },

        // 禁止 document.writeln
        {
          object: 'document',
          property: 'writeln',
          message: '禁止使用 document.writeln',
        },
      ],

      // 提醒开发者检查危险的 DOM 操作
      'no-restricted-syntax': [
        'warn',

        {
          selector: "AssignmentExpression[left.property.name='innerHTML']",
          message: '避免直接设置 innerHTML，防止 XSS 注入',
        },

        {
          selector: "AssignmentExpression[left.property.name='outerHTML']",
          message: '避免直接设置 outerHTML，防止 XSS 注入',
        },

        {
          selector: "CallExpression[callee.property.name='insertAdjacentHTML']",
          message: '插入 HTML 前必须进行安全检查',
        },
      ],

      // ==========================================
      // 3. 正则表达式安全
      // ==========================================

      // 检查可能造成 ReDoS 的正则表达式
      'security/detect-unsafe-regex': 'warn',

      // 检查动态构建的正则表达式
      'security/detect-non-literal-regexp': 'warn',

      // ==========================================
      // 4. 对象及数据访问安全
      // ==========================================

      // 禁止直接调用对象原型上的部分内置方法
      'no-prototype-builtins': 'error',

      // 动态对象属性访问检查
      // 动态表单、动态表格中容易产生误报
      'security/detect-object-injection': 'off',

      // ==========================================
      // 5. 基础安全检查
      // ==========================================

      // 禁止不安全的可选链操作
      'no-unsafe-optional-chaining': 'error',

      // 禁止非法控制流
      'no-unsafe-finally': 'error',

      // 禁止 debugger
      'no-debugger': 'error',
    },
  },

  // ==========================================
  // 6. TypeScript 类型感知安全规则
  // ==========================================
  {
    name: 'project/typescript-security',

    files: ['src/**/*.{ts,tsx,vue}'],

    rules: {
      'no-implied-eval': 'off',

      '@typescript-eslint/no-implied-eval': 'error',
    },
  },

  // ==========================================
  // 7. Vue 组件安全规范
  // ==========================================
  {
    name: 'project/vue-security',

    files: ['src/**/*.vue'],

    rules: {
      // 禁止未经安全审查直接渲染 HTML
      'vue/no-v-html': 'error',

      // 禁止在 computed 中执行副作用
      'vue/no-side-effects-in-computed-properties': 'error',
    },
  },
]
