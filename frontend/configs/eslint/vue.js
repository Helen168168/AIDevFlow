export default {
  name: 'project/vue',

  files: ['src/**/*.vue'],

  rules: {
    // ==========================================
    // 1. 组件结构
    // ==========================================

    // 统一使用 Composition API + script setup
    'vue/component-api-style': ['error', ['script-setup']],

    // 统一组件区块顺序
    'vue/block-order': [
      'error',
      {
        order: ['script', 'template', 'style'],
      },
    ],

    // 统一使用 TypeScript
    'vue/block-lang': [
      'error',
      {
        script: {
          lang: 'ts',
        },
      },
    ],

    // 统一编译器宏声明顺序
    'vue/define-macros-order': [
      'error',
      {
        order: ['defineOptions', 'defineProps', 'defineEmits', 'defineSlots'],
        defineExposeLast: true,
      },
    ],

    // ==========================================
    // 2. Props 规范
    // ==========================================

    // 禁止直接修改 Props
    'vue/no-mutating-props': 'error',

    // 使用 TypeScript 类型声明 Props
    'vue/define-props-declaration': ['error', 'type-based'],

    // 可选 Props 设置默认值
    'vue/require-default-prop': 'warn',

    // Props 类型必须明确
    'vue/require-prop-types': 'error',

    // 必填 Props 不应同时设置默认值
    'vue/no-required-prop-with-default': 'error',

    // ==========================================
    // 3. Emits 规范
    // ==========================================

    // 所有事件必须显式声明
    'vue/require-explicit-emits': 'error',

    // 使用 TypeScript 声明 Emits
    'vue/define-emits-declaration': ['error', 'type-based'],

    // 检查声明后未使用的事件
    'vue/no-unused-emit-declarations': 'warn',

    // ==========================================
    // 4. 响应式及数据流
    // ==========================================

    // computed 中禁止执行副作用
    'vue/no-side-effects-in-computed-properties': 'error',

    // computed 中禁止执行异步操作
    'vue/no-async-in-computed-properties': 'error',

    // computed 必须返回值
    'vue/return-in-computed-property': 'error',

    // 检查 ref 使用错误
    'vue/no-ref-as-operand': 'error',

    // 检查错误使用 reactive/toRefs
    'vue/no-ref-object-reactivity-loss': 'error',

    // 禁止无意义的 watch
    'vue/no-useless-v-bind': 'warn',

    // ==========================================
    // 5. 生命周期
    // ==========================================

    // 禁止在普通 await 后注册生命周期
    'vue/no-lifecycle-after-await': 'error',

    // 检查 await 后不安全的 watch 注册
    'vue/no-watch-after-await': 'error',

    // defineExpose 必须在 await 前执行
    'vue/no-expose-after-await': 'error',

    // ==========================================
    // 6. 模板规范
    // ==========================================

    // v-for 必须使用 key
    'vue/require-v-for-key': 'error',

    // 禁止同一元素混用 v-if 和 v-for
    'vue/no-use-v-if-with-v-for': 'error',

    // 检查 v-model 合法性
    'vue/valid-v-model': 'error',

    // 检查插槽使用方式
    'vue/valid-v-slot': 'error',

    // 禁止模板变量遮蔽
    'vue/no-template-shadow': 'error',

    // 禁止重复属性
    'vue/no-duplicate-attributes': 'error',

    // 限制 v-html，降低 XSS 风险
    'vue/no-v-html': 'warn',

    // 统一模板属性顺序
    'vue/attributes-order': 'warn',

    // ==========================================
    // 7. 无效代码检查
    // ==========================================

    // 禁止未使用的组件
    'vue/no-unused-components': 'error',

    // 禁止未使用的模板变量
    'vue/no-unused-vars': 'error',

    // 检查未使用的模板 ref
    'vue/no-unused-refs': 'warn',

    // 检查空组件区块
    'vue/no-empty-component-block': 'warn',
  },
}
