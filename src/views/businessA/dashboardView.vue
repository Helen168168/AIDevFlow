<script setup lang="ts">
import AppShell from '@/components/appShell/appShell.vue'
import { useAuthStore } from '@/stores/auth'
import { usePermissionStore } from '@/stores/permission'

defineOptions({ name: 'BusinessAView' })

const authStore = useAuthStore()
const permissionStore = usePermissionStore()
</script>

<template>
  <AppShell>
    <section class="hero">
      <div>
        <p class="eyebrow">ROUTE & STATE LAB</p>
        <h1>登录与权限验证工作台</h1>
        <p class="hero__description">
          当前页面由后端动态路由返回。切换不同演示账号，可以验证菜单、路由和权限状态是否正确变化。
        </p>
      </div>
      <div class="role-card">
        <span>当前角色</span>
        <strong>{{ authStore.roles.join(' / ') }}</strong>
      </div>
    </section>

    <section class="metric-grid">
      <article>
        <span>登录状态</span>
        <strong>已登录</strong>
        <small>Token 已恢复到 Auth Store</small>
      </article>
      <article>
        <span>动态路由</span>
        <strong>{{ permissionStore.accessRoutes.length }}</strong>
        <small>当前账号可访问页面</small>
      </article>
      <article>
        <span>权限标识</span>
        <strong>{{ authStore.permissions.length }}</strong>
        <small>{{ authStore.permissions.join(', ') || '无额外权限' }}</small>
      </article>
    </section>

    <section class="guide-card">
      <div>
        <h2>建议验证顺序</h2>
        <p>用管理员配置角色路由，然后退出并使用运营或访客账号重新登录。</p>
      </div>
      <ol>
        <li>确认顶部菜单与当前角色一致。</li>
        <li>进入人员管理，验证 Axios 查询与 Pinia 状态。</li>
        <li>进入路由配置，修改角色权限并保存。</li>
        <li>切换账号，确认动态路由已经改变。</li>
      </ol>
    </section>
  </AppShell>
</template>

<style scoped lang="scss">
.hero {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 32px;
  padding: 42px;
  border-radius: 24px;
  color: white;
  background: linear-gradient(135deg, #152d64, #2468f2 70%, #48a7ff);
  box-shadow: 0 22px 55px rgb(33 82 177 / 20%);

  h1 {
    margin: 8px 0 12px;
    font-size: clamp(30px, 4vw, 46px);
  }

  &__description {
    max-width: 680px;
    margin: 0;
    color: rgb(255 255 255 / 76%);
    line-height: 1.8;
  }
}

.eyebrow {
  margin: 0;
  color: #9fd5ff;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.15em;
}

.role-card {
  min-width: 150px;
  padding: 18px;
  border: 1px solid rgb(255 255 255 / 20%);
  border-radius: 16px;
  background: rgb(255 255 255 / 10%);

  span,
  strong {
    display: block;
  }

  span {
    margin-bottom: 6px;
    color: rgb(255 255 255 / 65%);
    font-size: 13px;
  }
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
  margin-top: 22px;

  article {
    padding: 24px;
    border: 1px solid #e4eaf3;
    border-radius: 18px;
    background: white;
  }

  span,
  strong,
  small {
    display: block;
  }

  span,
  small {
    color: #7c879a;
  }

  strong {
    margin: 10px 0;
    color: #172033;
    font-size: 27px;
  }
}

.guide-card {
  display: grid;
  grid-template-columns: 0.8fr 1.2fr;
  gap: 44px;
  margin-top: 22px;
  padding: 30px;
  border: 1px solid #e4eaf3;
  border-radius: 18px;
  background: white;

  h2 {
    margin-top: 0;
  }

  p,
  li {
    color: #69758a;
    line-height: 1.8;
  }
}

@media (max-width: 760px) {
  .hero,
  .guide-card {
    display: block;
  }

  .role-card {
    margin-top: 24px;
  }

  .metric-grid {
    grid-template-columns: 1fr;
  }
}
</style>
