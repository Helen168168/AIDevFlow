<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { CommonForm, type CommonFormField } from '@/components/commonForm'
import { useAuthStore } from '@/stores/auth'
import type { LoginRequest } from '@/types/auth'

defineOptions({ name: 'LoginView' })

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

// 控制按钮加载状态，防止用户连续重复提交。

const formRef = ref<FormInstance>()

const submitting = ref(false)
const errorMessage = ref('')
const form = reactive<LoginRequest>({ username: '', password: '' })
const demoAccounts = [
  { username: 'admin', password: 'admin123', label: '管理员', access: '全部页面' },
  { username: 'operator', password: 'operator123', label: '运营', access: '工作台、人员管理' },
  { username: 'viewer', password: 'viewer123', label: '访客', access: '仅工作台' },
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
]

const rules: FormRules<LoginRequest> = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}


function selectAccount(account: LoginRequest): void {
  form.username = account.username
  form.password = account.password
}

async function submit(): Promise<void> {


  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  errorMessage.value = ''
  try {
    await authStore.login(form)
    await router.replace(redirectPath.value)
  } catch (error: unknown) {
    errorMessage.value = error instanceof Error ? error.message : '用户名或密码错误'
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
      />

      <ElForm
        ref="formRef"
        :model="form"
        :rules="rules"
        label-position="top"
        @submit.prevent="submit"
      >
        <ElFormItem label="用户名" prop="username">
          <ElInput v-model="form.username" size="large" autocomplete="username" />
        </ElFormItem>
        <ElFormItem label="密码" prop="password">
          <ElInput
            v-model="form.password"
            size="large"
            type="password"
            show-password
            autocomplete="current-password"
            @keyup.enter="submit"
          />
        </ElFormItem>
        <ElButton class="submit" type="primary" size="large" :loading="submitting" @click="submit"
          >登录</ElButton
        >
      </ElForm>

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
.submit {
  width: 100%;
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
