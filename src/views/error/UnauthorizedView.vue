<script setup lang="ts">
defineOptions({ name: 'UnauthorizedView' })
</script>

<template>
  <main class="unauthorized">
    <h1>401</h1>
    <p>你没有访问该页面的权限。</p>
    <RouterLink to="/">返回首页</RouterLink>
  </main>
</template>

<style scoped lang="scss">
.unauthorized {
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
