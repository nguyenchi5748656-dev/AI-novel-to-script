<template>
  <div class="card stats-card" v-if="novelStore.analysisData">
    <div class="card-head">文件统计</div>
    <div class="mini-stats">
      <StatItem label="总字符" :value="novelStore.analysisData.char_count" />
      <StatItem label="Token" :value="novelStore.analysisData.token_estimate" />
      <StatItem label="章数" :value="novelStore.analysisData.total_chapters" />
      <StatItem label="对白" :value="novelStore.analysisData.dialogue_count" />
    </div>
    <div class="info-row" v-if="novelStore.analysisData.detected_format">
      <span class="info-label">章节格式</span>
      <code>{{ novelStore.analysisData.detected_format?.substring(0, 30) }}</code>
    </div>
    <div class="info-row">
      <span class="info-label">处理策略</span>
      <span id="info-strategy">{{ novelStore.analysisData.strategy }}</span>
    </div>
  </div>
</template>

<script setup>
import { useNovelStore } from '@/stores/useNovelStore'
import StatItem from './StatItem.vue'

const novelStore = useNovelStore()
</script>
