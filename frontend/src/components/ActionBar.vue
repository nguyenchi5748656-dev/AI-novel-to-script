<template>
  <div class="action-bar">
    <button
      v-if="uiStore.activeTab === 'analyze'"
      class="btn-accent"
      :disabled="!novelStore.file"
      @click="handleAnalyze"
    >开始分析</button>

    <button
      v-if="uiStore.activeTab === 'convert'"
      class="btn-accent"
      :disabled="!novelStore.file || agentStore.isRunning"
      @click="handleConvert"
    >{{ agentStore.isRunning ? 'Agent 运行中...' : '启动 Agent' }}</button>

    <button
      v-if="uiStore.activeTab === 'validate'"
      class="btn-outline"
      @click="triggerValidate"
    >上传 YAML 校验</button>
    <input ref="validateInput" type="file" accept=".yaml,.yml" @change="handleValidate" style="display:none" />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useUIStore } from '@/stores/useUIStore'
import { useNovelStore } from '@/stores/useNovelStore'
import { useConvertStore } from '@/stores/useConvertStore'
import { useAgentStore } from '@/stores/useAgentStore'

const uiStore = useUIStore()
const novelStore = useNovelStore()
const convertStore = useConvertStore()
const agentStore = useAgentStore()
const validateInput = ref(null)

async function handleAnalyze() {
  await novelStore.analyze()
}

async function handleConvert() {
  if (!novelStore.file) return
  convertStore.isConverting = true
  convertStore.error = ''
  uiStore.switchTab('convert')

  try {
    await agentStore.startJob(novelStore.file, convertStore.config)
  } catch (e) {
    convertStore.error = e.message || String(e)
  } finally {
    convertStore.isConverting = false
  }
}

function triggerValidate() {
  validateInput.value?.click()
}

async function handleValidate(e) {
  const file = e.target.files?.[0]
  if (!file) return
  const fd = new FormData()
  fd.append('file', file)
  const res = await fetch('/api/validate', { method: 'POST', body: fd })
  novelStore.validationReport = await res.json()
}
</script>
