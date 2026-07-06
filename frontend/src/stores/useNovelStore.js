import { ref, computed } from 'vue'
import { defineStore } from 'pinia'

export const useNovelStore = defineStore('novel', () => {
  const file = ref(null)
  const fileName = ref('')
  const analysisData = ref(null)
  const scriptResult = ref(null)
  const validationReport = ref(null)
  const yamlContent = ref('')
  const yamlPath = ref('')

  const hasResult = computed(() => !!scriptResult.value)
  const characterCount = computed(() => scriptResult.value?.stats?.character_count || 0)
  const sceneCount = computed(() => scriptResult.value?.stats?.scene_count || 0)
  const beatCount = computed(() => scriptResult.value?.stats?.beat_count || 0)

  function setFile(f) {
    file.value = f
    fileName.value = f.name
    analysisData.value = null
    scriptResult.value = null
    validationReport.value = null
  }

  async function analyze() {
    if (!file.value) return
    const fd = new FormData()
    fd.append('file', file.value)
    const res = await fetch('/api/analyze', { method: 'POST', body: fd })
    analysisData.value = await res.json()
  }

  function setScriptResult(data) {
    scriptResult.value = data
    validationReport.value = data.validation
    yamlContent.value = data.yaml_content || ''
    yamlPath.value = data.yaml_path || ''
  }

  function reset() {
    file.value = null
    fileName.value = ''
    analysisData.value = null
    scriptResult.value = null
    validationReport.value = null
  }

  return {
    file, fileName, analysisData, scriptResult, validationReport,
    yamlContent, yamlPath,
    hasResult, characterCount, sceneCount, beatCount,
    setFile, analyze, setScriptResult, reset
  }
})
