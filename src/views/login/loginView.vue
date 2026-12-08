<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { CommonForm, type CommonFormField } from '@/components/commonForm'
import { getCaptchaApi } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'
import type { LoginRequest } from '@/types/auth'

defineOptions({ name: 'LoginView' })

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

// 控制按钮加载状态，防止用户连续重复提交。
const submitting = ref(false)
const errorMessage = ref('')
const form = reactive<LoginRequest>({ username: '', password: '', uuid: null, captcha: '' })
const captchaImage = ref('')
const captchaEnabled = ref(true)
const demoAccounts = [
  { username: 'admin', password: '123456', label: '管理员', access: '本地测试账号' },
]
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
  {
    prop: 'captcha',
    label: '验证码',
    placeholder: '请输入图片验证码',
    rules: [{ required: true, message: '请输入验证码', trigger: 'blur' }],
  },
]

function selectAccount(account: { username: string; password: string }): void {
  form.username = account.username
  form.password = account.password
}

async function loadCaptcha(): Promise<void> {
  const data = await getCaptchaApi()
  captchaEnabled.value = data.is_enabled
  form.uuid = data.uuid
  form.captcha = ''
  captchaImage.value = `data:image/jpeg;base64,${data.image}`
}

onMounted(() => {
  void loadCaptcha()
})

async function submit(): Promise<void> {
  submitting.value = true
  errorMessage.value = ''
  try {
    await authStore.login(form)
    await router.replace(redirectPath.value)
  } catch (error: unknown) {
    errorMessage.value = error instanceof Error ? error.message : '用户名或密码错误'
    await loadCaptcha()
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <main class="login-page">
    <section class="login-card">
      <p class="eyebrow">ROUTE & STATE LAB</p>
      <h1>权限验证登录</h1>
      <p class="description">选择不同角色，验证登录、状态管理和动态路由。</p>
      <div class="demo-accounts">
        <button
          v-for="account in demoAccounts"
          :key="account.username"
          type="button"
          :class="{ active: form.username === account.username }"
          @click="selectAccount(account)"
        >
          <strong>{{ account.label }}</strong><span>{{ account.access }}</span>
        </button>
      </div>
      <ElAlert v-if="errorMessage" :title="errorMessage" type="error" show-icon :closable="false" />

      <CommonForm
        v-model="form"
        :fields="fields"
        :loading="submitting"
        submit-text="登录"
        @submit="submit"
      >
        <template #captcha="{ model }">
          <div class="captcha-field">
            <ElInput v-model="model.captcha" placeholder="请输入验证码" />
            <img
              v-if="captchaEnabled && captchaImage"
              :src="captchaImage"
              alt="验证码"
              title="点击换一张"
              @click="loadCaptcha"
            />
          </div>
        </template>
      </CommonForm>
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
    linear-gradient(135deg, #eef4ff, #f8fafc 48%, #edf7f4);
}
.login-card {
  width: min(100%, 500px);
  padding: 40px;
  border-radius: 20px;
  background: rgb(255 255 255 / 94%);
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
.eyebrow {
  margin: 0;
  color: #2563eb;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.14em;
}
h1 {
  margin: 8px 0;
  font-size: 30px;
}
.description {
  margin: 0 0 24px;
  color: #64748b;
}
.demo-accounts {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 9px;
  margin-bottom: 24px;
}
.demo-accounts button {
  padding: 12px 8px;
  border: 1px solid #dfe6f1;
  border-radius: 12px;
  background: #f8faff;
  cursor: pointer;
  text-align: left;
}
.demo-accounts button.active,
.demo-accounts button:hover {
  border-color: #5282f5;
  background: #edf3ff;
}
.demo-accounts strong,
.demo-accounts span {
  display: block;
}
.demo-accounts span {
  margin-top: 4px;
  color: #8490a4;
  font-size: 11px;
}
.el-alert {
  margin-bottom: 18px;
}
.captcha-field {
  display: flex;
  width: 100%;
  gap: 12px;
}
.captcha-field img {
  width: 120px;
  height: 40px;
  border-radius: 6px;
  cursor: pointer;
  object-fit: cover;
}
@media (max-width: 520px) {
  .login-card {
    padding: 28px 22px;
  }
  .demo-accounts {
    grid-template-columns: 1fr;
  }
}
</style>
