import checkFile from 'eslint-plugin-check-file'

export default [
  // ==========================================
  // 1. TypeScript 命名规范
  // ==========================================
  {
    name: 'project/typescript-naming',

    files: ['src/**/*.{ts,tsx,vue}'],

    rules: {
      '@typescript-eslint/naming-convention': [
        'error',

        // 解构外部数据：保留原始字段名称
        {
          selector: 'variable',
          modifiers: ['destructured'],
          format: null,
        },

        // const 常量：userName、MAX_RETRY_COUNT
        // 放在普通变量之前，避免规则被提前匹配
        {
          selector: 'variable',
          modifiers: ['const'],
          format: ['camelCase', 'UPPER_CASE'],
        },

        // 普通变量：userName
        {
          selector: 'variable',
          format: ['camelCase'],
        },

        // 函数：getUserInfo
        {
          selector: 'function',
          format: ['camelCase'],
        },

        // 函数参数：userId
        {
          selector: 'parameter',
          format: ['camelCase'],
          leadingUnderscore: 'allow',
        },

        // 类：RequestClient
        {
          selector: 'class',
          format: ['PascalCase'],
        },

        // 接口：UserInfo
        {
          selector: 'interface',
          format: ['PascalCase'],
        },

        // 类型：FormField
        {
          selector: 'typeAlias',
          format: ['PascalCase'],
        },

        // 枚举：UserStatus
        {
          selector: 'enum',
          format: ['PascalCase'],
        },

        // 枚举成员：Active、DISABLED
        {
          selector: 'enumMember',
          format: ['PascalCase', 'UPPER_CASE'],
        },

        // 泛型：T、TData、TResult
        {
          selector: 'typeParameter',
          format: ['PascalCase'],
        },

        // 静态只读属性：MAX_COUNT
        // 放在普通类属性之前
        {
          selector: 'classProperty',
          modifiers: ['static', 'readonly'],
          format: ['camelCase', 'UPPER_CASE'],
        },

        // 类属性：userName
        {
          selector: 'classProperty',
          format: ['camelCase'],
          leadingUnderscore: 'allow',
        },

        // 类方法：getUserInfo
        {
          selector: 'classMethod',
          format: ['camelCase'],
          leadingUnderscore: 'allow',
        },
      ],
    },
  },

  // ==========================================
  // 2. Vue 组件命名规范
  // ==========================================
  {
    name: 'project/vue-naming',

    files: ['src/**/*.vue'],

    rules: {
      // 组件名称必须由多个单词组成
      'vue/multi-word-component-names': [
        'error',
        {
          ignores: ['App'],
        },
      ],

      // 组件定义：CommonForm、DashboardView
      'vue/component-definition-name-casing': ['error', 'PascalCase'],

      // 模板组件：<CommonForm />
      'vue/component-name-in-template-casing': [
        'error',
        'PascalCase',
        {
          registeredComponentsOnly: false,
        },
      ],

      // 组件名称与文件名称匹配
      // 允许文件与组件名称仅存在大小写差异
      'vue/match-component-file-name': [
        'error',
        {
          extensions: ['vue'],
          shouldMatchCase: false,
        },
      ],

      // Props 定义：showReset
      'vue/prop-name-casing': ['error', 'camelCase'],

      // 模板 Props：show-reset
      'vue/attribute-hyphenation': ['error', 'always'],

      // 自定义事件：selection-change
      'vue/custom-event-name-casing': ['error', 'kebab-case'],

      // 模板事件：@selection-change
      'vue/v-on-event-hyphenation': ['error', 'always'],
    },
  },

  // 页面文件使用 camelCase，组件定义使用 PascalCase。
  // 两者仅首字母大小写不同，分别由文件规则和组件规则独立校验。
  {
    name: 'project/view-component-naming',

    files: ['src/views/**/*.vue'],

    rules: {
      'vue/match-component-file-name': 'off',
    },
  },

  // ==========================================
  // 3. 文件及目录命名规范
  // ==========================================
  {
    name: 'project/file-naming',

    files: ['src/**/*.{js,jsx,ts,tsx,vue}'],

    plugins: {
      'check-file': checkFile,
    },

    rules: {
      // ==========================================
      // 文件命名
      // ==========================================

      'check-file/filename-naming-convention': [
        'error',
        {
          // 公共组件：大驼峰
          // CommonForm.vue
          'src/components/common*/**/*.vue': 'PASCAL_CASE',

          // 业务页面：小驼峰
          // dashboardView.vue
          'src/views/**/*.vue': 'CAMEL_CASE',

          // 根应用组件：App.vue
          'src/*.vue': 'PASCAL_CASE',

          // JS、TS 文件：小驼峰
          // requestClient.ts
          'src/**/*.{js,jsx,ts,tsx}': 'CAMEL_CASE',
        },
        {
          ignoreMiddleExtensions: true,
        },
      ],

      // ==========================================
      // 目录命名
      // ==========================================

      // 所有目录统一使用小驼峰
      'check-file/folder-naming-convention': [
        'error',
        {
          'src/**/': 'CAMEL_CASE',
        },
      ],
    },
  },

  // ==========================================
  // 4. Composable 文件命名规范
  // ==========================================
  {
    name: 'project/composable-naming',

    files: ['src/**/composables/**/*.{ts,js}'],

    ignores: ['**/index.ts', '**/index.js', '**/*.d.ts'],

    rules: {
      'check-file/filename-naming-convention': [
        'error',
        {
          // useAudioPlayer.ts
          'src/**/composables/**/*.{ts,js}': 'REGEX:^use[A-Z][a-zA-Z0-9]*$',
        },
        {
          ignoreMiddleExtensions: true,
        },
      ],
    },
  },

  // ==========================================
  // 5. 样式文件命名规范
  // ==========================================
  {
    name: 'project/style-file-naming',

    files: ['src/**/*.{css,scss,sass,less}'],

    plugins: {
      'check-file': checkFile,
    },

    // 仅检查文件路径，不解析 CSS 语法
    processor: 'check-file/eslint-processor-check-file',

    rules: {
      // 样式文件使用短横线命名
      // common-form.scss
      // login-page.scss
      'check-file/filename-naming-convention': [
        'error',
        {
          'src/**/*.{css,scss,sass,less}': 'KEBAB_CASE',
        },
        {
          ignoreMiddleExtensions: true,
        },
      ],
    },
  },
]
