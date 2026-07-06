<template>
  <div class="beat-bars" v-if="distribution">
    <div v-for="(count, type) in distribution" :key="type" class="beat-bar">
      <span class="beat-label">{{ type }}</span>
      <div class="bar">
        <div class="fill" :style="{ width: (count / max * 100) + '%', background: colors[type] || '#999' }" />
      </div>
      <span class="beat-count">{{ count }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useNovelStore } from '@/stores/useNovelStore'

const novelStore = useNovelStore()

const distribution = computed(() =>
  novelStore.scriptResult?.stats?.beat_distribution || null
)

const max = computed(() => {
  if (!distribution.value) return 1
  return Math.max(...Object.values(distribution.value), 1)
})

const colors = {
  narration: '#818cf8',
  dialogue: '#34d399',
  action: '#fbbf24',
  transition: '#a78bfa'
}
</script>
