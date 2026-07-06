<template>
  <div v-if="report">
    <h3>校验 <span :class="report.is_valid ? 'pass' : 'fail'">{{ report.summary }}</span></h3>
    <TransitionGroup name="list" tag="div">
      <div v-for="(e, i) in report.errors" :key="'err-'+i" class="issue error">
        [ERROR] {{ e.rule }}: {{ e.message }}
        <small v-if="e.location">{{ e.location }}</small>
      </div>
      <div v-for="(w, i) in report.warnings" :key="'warn-'+i" class="issue warn">
        [WARN] {{ w.rule }}: {{ w.message }}
        <small v-if="w.location">{{ w.location }}</small>
      </div>
    </TransitionGroup>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useNovelStore } from '@/stores/useNovelStore'

const novelStore = useNovelStore()
const report = computed(() => novelStore.validationReport)
</script>
