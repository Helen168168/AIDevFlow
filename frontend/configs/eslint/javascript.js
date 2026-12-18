export default {
  name: 'project/javascript',

  files: ['src/**/*.{js,jsx,ts,tsx,vue}'],

  rules: {
    // ==========================================
    // 1. 变量声明
    // ==========================================

    // 禁止使用 var
    'no-var': 'error',

    // 不需要重新赋值时使用 const
    'prefer-const': 'error',

    // 禁止重新赋值函数参数
    'no-param-reassign': [
      'error',
      {
        props: false,
      },
    ],

    // ==========================================
    // 2. 逻辑判断
    // ==========================================

    // 必须使用 === 和 !==
    eqeqeq: ['error', 'always'],

    // 控制语句必须使用大括号
    curly: ['error', 'all'],

    // 禁止嵌套三元表达式
    'no-nested-ternary': 'warn',

    // 禁止不必要的 return await 之外的控制流跳转
    'no-else-return': 'warn',

    // 禁止无意义的布尔类型转换
    'no-extra-boolean-cast': 'error',

    // ==========================================
    // 3. 函数规范
    // ==========================================

    // 保持函数返回行为一致
    'consistent-return': 'warn',

    // 优先使用箭头回调函数
    'prefer-arrow-callback': 'error',

    // 禁止直接抛出非 Error 对象（仅 JS 启用）
    // TypeScript 使用对应的类型感知规则

    // ==========================================
    // 4. 现代 JavaScript 语法
    // ==========================================

    // 优先使用对象简写
    'object-shorthand': ['error', 'always'],

    // 优先使用模板字符串
    'prefer-template': 'warn',

    // 优先使用点语法访问属性
    'dot-notation': 'warn',

    // 优先使用剩余参数
    'prefer-rest-params': 'error',

    // 优先使用展开运算符
    'prefer-spread': 'error',

    // ==========================================
    // 5. 异步处理
    // ==========================================

    // 禁止 Promise executor 使用 async
    'no-async-promise-executor': 'error',

    // 禁止 Promise executor 返回值
    'no-promise-executor-return': 'error',

    // ==========================================
    // 6. 调试规范
    // ==========================================

    // 禁止 debugger
    'no-debugger': 'error',

    // 允许 warn 和 error，限制普通日志
    'no-console': [
      'warn',
      {
        allow: ['warn', 'error'],
      },
    ],
  },
}
