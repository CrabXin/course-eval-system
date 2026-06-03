<template>
  <!-- 根组件：仅承载路由出口，具体布局在各页面/Layout 中 -->
  <router-view />
</template>

<script setup>
// 根组件无额外逻辑
</script>

<style>
/* 全局基础样式 */
html, body, #app {
  margin: 0;
  height: 100%;
  font-family: -apple-system, 'PingFang SC', 'Microsoft YaHei', sans-serif;
  background: #f5f7fa;
}
</style>
