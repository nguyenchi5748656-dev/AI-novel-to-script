<template>
  <div class="stat-item">
    <div class="stat-num">{{ formatted }}</div>
    <div class="stat-label">{{ label }}</div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ label: String, value: [Number, String] })
const formatted = computed(() => Number(props.value || 0).toLocaleString())
</script>
