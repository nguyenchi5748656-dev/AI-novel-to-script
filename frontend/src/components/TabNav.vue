<template>
  <nav class="tabs">
    <button
      v-for="tab in tabs" :key="tab.id"
      :class="['tab', { active: uiStore.activeTab === tab.id }]"
      @click="uiStore.switchTab(tab.id)"
    >{{ tab.label }}</button>
  </nav>
</template>

<script setup>
import { useUIStore } from '@/stores/useUIStore'

const uiStore = useUIStore()
const tabs = [
  { id: 'analyze', label: '分析' },
  { id: 'convert', label: '转换' },
  { id: 'validate', label: '校验' }
]
</script>
