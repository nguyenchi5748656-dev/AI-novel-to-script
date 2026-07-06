<template>
  <div class="stats-row" v-if="novelStore.scriptResult?.stats">
    <StatItem label="角色" :value="novelStore.scriptResult.stats.character_count" />
    <StatItem label="幕数" :value="novelStore.scriptResult.stats.act_count" />
    <StatItem label="场次" :value="novelStore.scriptResult.stats.scene_count" />
    <StatItem label="节拍" :value="novelStore.scriptResult.stats.beat_count" />
  </div>
</template>

<script setup>
import { useNovelStore } from '@/stores/useNovelStore'
import StatItem from './StatItem.vue'

const novelStore = useNovelStore()
</script>
