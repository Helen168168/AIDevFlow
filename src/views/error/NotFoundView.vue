<script setup lang="ts">
defineOptions({ name: 'NotFoundView' })
</script>

<template>
  <main class="not-found">
    <h1>404</h1>
    <p>页面不存在或你没有访问权限。</p>
    <RouterLink to="/">返回首页</RouterLink>
  </main>
</template>

<style scoped lang="scss">
.not-found {
  min-height: 100vh;
  display: grid;
  place-content: center;
  text-align: center;

  h1 {
    margin: 0;
    font-size: 72px;
  }
}
</style>
