<template>
  <header class="topbar">
    <div class="topbar-inner">
      <h1 class="logo" @click="$emit('goHome')">AI 小说转剧本</h1>
      <span class="topbar-ver">v0.2</span>
    </div>
  </header>
</template>

<script setup>
defineEmits(['goHome'])
</script>
