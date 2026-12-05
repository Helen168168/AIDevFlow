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

        // 普通变量：userName
        {
          selector: 'variable',
          format: ['camelCase'],
        },

        // const 变量：userName、MAX_COUNT
        {
          selector: 'variable',
          modifiers: ['const'],
          format: ['camelCase', 'UPPER_CASE'],
        },

        // 解构外部数据时允许保留原字段名称
        {
          selector: 'variable',
          modifiers: ['destructured'],
          format: null,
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

        // 枚举成员：Active、Disabled
        {
          selector: 'enumMember',
          format: ['PascalCase', 'UPPER_CASE'],
        },

        // 泛型：T、TData、TResult
        {
          selector: 'typeParameter',
          format: ['PascalCase'],
        },

        // 类属性：userName
        {
          selector: 'classProperty',
          format: ['camelCase'],
          leadingUnderscore: 'allow',
        },

        // 静态只读属性：MAX_COUNT
        {
          selector: 'classProperty',
          modifiers: ['static', 'readonly'],
          format: ['camelCase', 'UPPER_CASE'],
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

      // 组件定义：CommonForm
      'vue/component-definition-name-casing': ['error', 'PascalCase'],

      // 模板组件：<CommonForm />
      'vue/component-name-in-template-casing': [
        'error',
        'PascalCase',
        {
          registeredComponentsOnly: false,
        },
      ],

      // 组件名称与文件名称一致
      'vue/match-component-file-name': 'error',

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
      // 文件命名规范
      'check-file/filename-naming-convention': [
        'error',
        {
          // 公共组件：大驼峰
          'src/components/**/*.vue': 'PASCAL_CASE',

          // 业务页面组件：大驼峰，并与组件名称保持一致
          'src/views/**/*.vue': 'PASCAL_CASE',

          // 普通代码文件：小驼峰
          'src/**/*.{js,jsx,ts,tsx}': 'CAMEL_CASE',

          // 样式文件：小驼峰
          'src/**/*.{css,scss,sass,less}': 'CAMEL_CASE',
        },
        {
          ignoreMiddleExtensions: true,
        },
      ],

      // 所有目录：小驼峰
      'check-file/folder-naming-convention': [
        'error',
        {
          'src/**/': 'CAMEL_CASE',
        },
      ],
      'vue/match-component-file-name': [
        'error',
        {
          extensions: ['vue'],
          shouldMatchCase: false,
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
          'src/**/composables/**/*.{ts,js}': 'use[A-Z]*',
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
      'check-file/filename-naming-convention': [
        'error',
        {
          'src/**/*.{css,scss,sass,less}': 'KEBAB_CASE',
        },
        {
          ignoreMiddleExtensions: true,
        },
      ],

      'check-file/folder-naming-convention': [
        'error',
        {
          'src/**/': 'KEBAB_CASE',
        },
      ],
    },
  },
]
