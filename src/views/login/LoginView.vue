<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { CommonForm, type CommonFormField } from '@/components/common-form'
import { useAuthStore } from '@/stores/auth'
import type { LoginRequest } from '@/types/auth'

defineOptions({ name: 'LoginView' })

// 当前路由用于读取 redirect，Router 用于登录成功后的页面跳转。
const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
// 控制按钮加载状态，防止用户连续重复提交。
const submitting = ref(false)
const errorMessage = ref('')
const form = reactive<LoginRequest>({ username: '', password: '' })
// 没有 redirect 参数时，登录成功默认进入根地址，再由守卫跳到首个权限页面。
const redirectPath = computed(() =>
  typeof route.query.redirect === 'string' ? route.query.redirect : '/',
)

// 前端基础必填校验；账号密码是否正确仍由 Python 后端判断。
const fields: CommonFormField[] = [
  {
    prop: 'username',
    label: '用户名',
    placeholder: '请输入用户名',
    autocomplete: 'username',
    rules: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  },
  {
    prop: 'password',
    label: '密码',
    type: 'password',
    placeholder: '请输入密码',
    autocomplete: 'current-password',
    rules: [{ required: true, message: '请输入密码', trigger: 'blur' }],
  },
]

/** 校验表单、调用登录接口，并跳转到用户最初想访问的页面。 */
async function submit(): Promise<void> {
  submitting.value = true
  errorMessage.value = ''

  try {
    // Store 会调用登录接口，并保存后端返回的唯一 Token。
    await authStore.login(form)
    await router.replace(redirectPath.value)
  } catch (error: unknown) {
    // request 已把后端 msg 转换成 Error.message，这里直接展示即可。
    errorMessage.value = error instanceof Error ? error.message : '用户名或密码错误'
  } finally {
    // 无论成功还是失败，都结束按钮加载状态。
    submitting.value = false
  }
}
</script>

<template>
  <main class="login-page">
    <section class="login-card">
      <div class="login-card__header">
        <p class="login-card__eyebrow">AI CONTENT GROWTH</p>
        <h1>欢迎回来</h1>
        <p>登录后进入内容增长工作台</p>
      </div>

      <ElAlert v-if="errorMessage" :title="errorMessage" type="error" show-icon :closable="false" />

      <CommonForm
        v-model="form"
        :fields="fields"
        :loading="submitting"
        submit-text="登录"
        @submit="submit"
      />
    </section>
  </main>
</template>

<style scoped lang="scss">
.login-page {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 24px;
  background:
    radial-gradient(circle at 15% 20%, rgb(74 144 226 / 20%), transparent 32%),
    linear-gradient(135deg, #eef4ff 0%, #f8fafc 48%, #edf7f4 100%);
}

.login-card {
  width: min(100%, 420px);
  padding: 40px;
  border: 1px solid rgb(255 255 255 / 75%);
  border-radius: 20px;
  background: rgb(255 255 255 / 92%);
  box-shadow: 0 24px 70px rgb(40 63 95 / 14%);

  &__header {
    margin-bottom: 28px;

    h1 {
      margin: 8px 0;
      font-size: 30px;
    }

    p:last-child {
      margin: 0;
      color: #64748b;
    }
  }

  &__eyebrow {
    margin: 0;
    color: #2563eb;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.14em;
  }

  .el-alert {
    margin-bottom: 20px;
  }

  :deep(.common-form__actions .el-button) {
    width: 100%;
    margin-top: 8px;
  }
}

@media (max-width: 520px) {
  .login-card {
    padding: 28px 22px;
  }
}
</style>
