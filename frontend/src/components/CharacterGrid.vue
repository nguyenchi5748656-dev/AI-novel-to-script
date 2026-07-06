<template>
  <div v-if="novelStore.scriptResult?.characters?.length">
    <h3>角色表 ({{ novelStore.scriptResult.characters.length }})</h3>
    <div class="char-grid">
      <div
        v-for="c in novelStore.scriptResult.characters" :key="c.id"
        class="char-chip"
      >
        <b>{{ c.name }}</b>
        <span class="badge-sm" v-if="c.archetype">{{ c.archetype }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useNovelStore } from '@/stores/useNovelStore'
const novelStore = useNovelStore()
</script>
