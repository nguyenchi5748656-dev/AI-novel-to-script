<template>
  <div class="card upload-card">
    <div class="card-head">文件上传</div>
    <div
      class="upload-zone"
      :class="{ 'drag-over': isDragging }"
      @click="triggerInput"
      @dragover.prevent="isDragging = true"
      @dragleave="isDragging = false"
      @drop.prevent="handleDrop"
    >
      <input ref="fileInput" type="file" accept=".txt,.md" @change="handleFile" />
      <div class="zone-inner">
        <div class="zone-icon">+</div>
        <div>{{ novelStore.fileName || '点击或拖拽上传小说' }}</div>
        <div class="zone-hint">支持 .txt / .md</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useNovelStore } from '@/stores/useNovelStore'

const novelStore = useNovelStore()
const fileInput = ref(null)
const isDragging = ref(false)

function triggerInput() { fileInput.value?.click() }

async function handleFile(e) {
  const file = e.target.files?.[0]
  if (!file) return
  novelStore.setFile(file)
  await novelStore.analyze()
}

function handleDrop(e) {
  isDragging.value = false
  if (e.dataTransfer.files.length) {
    const dt = new DataTransfer()
    dt.items.add(e.dataTransfer.files[0])
    fileInput.value.files = dt.files
    handleFile({ target: { files: dt.files } })
  }
}
</script>
