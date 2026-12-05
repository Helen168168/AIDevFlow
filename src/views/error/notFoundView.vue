<script setup lang="ts">
defineOptions({ name: 'NotFoundView' })
</script>

<template>
  <main class="error-page">
    <h1>404</h1>
    <p>页面不存在。</p>
    <RouterLink to="/">返回首页</RouterLink>
  </main>
</template>

<style scoped lang="scss">
.error-page {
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
