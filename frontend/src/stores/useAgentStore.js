import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import { useNovelStore } from './useNovelStore'

export const useAgentStore = defineStore('agent', () => {
  const jobId = ref(null)
  const plan = ref(null)
  const steps = ref([])
  const progress = ref(0)
  const message = ref('')
  const status = ref('')
  const events = ref([])
  const yamlPath = ref('')
  const artifacts = ref([])
  let eventSource = null

  const isRunning = computed(() => status.value === 'running' || status.value === 'queued')
  const isCompleted = computed(() => status.value === 'completed')
  const isFailed = computed(() => status.value === 'failed')

  async function startJob(file, config) {
    reset()
    const fd = new FormData()
    fd.append('file', file)
    fd.append('provider', config.provider)
    fd.append('model', config.model)
    fd.append('api_key', config.apiKey)
    fd.append('act_structure', config.actStructure)
    fd.append('title', config.title)
    fd.append('author', config.author)

    const res = await fetch('/api/jobs', { method: 'POST', body: fd })
    const data = await res.json()
    jobId.value = data.job_id
    plan.value = data.plan
    steps.value = data.plan.steps.map(s => ({ ...s, status: 'pending', progress: 0 }))
    status.value = data.status
    connectSSE(data.job_id)
    return data
  }

  function connectSSE(id) {
    disconnect()
    eventSource = new EventSource(`/api/jobs/${id}/events`)

    eventSource.onmessage = (e) => {
      try {
        const evt = JSON.parse(e.data)
        events.value.push(evt)
        progress.value = evt.progress || 0
        message.value = evt.message || ''
        status.value = evt.status || status.value
        artifacts.value = evt.artifacts || artifacts.value

        const step = steps.value.find(s => s.id === evt.stage)
        if (step) {
          step.status = evt.progress >= 100 ? 'completed' : 'running'
          step.progress = evt.progress || 0
        }

        if (evt.status === 'completed') {
          loadResult(id)
          disconnect()
        }
      } catch (_) {}
    }

    eventSource.onerror = () => { disconnect() }
  }

  function disconnect() {
    if (eventSource) { eventSource.close(); eventSource = null }
  }

  function reset() {
    disconnect()
    jobId.value = null
    plan.value = null
    steps.value = []
    progress.value = 0
    message.value = ''
    status.value = ''
    events.value = []
    yamlPath.value = ''
    artifacts.value = []
  }

  async function loadResult(id = jobId.value) {
    if (!id) return null
    const res = await fetch(`/api/jobs/${id}`)
    const data = await res.json()
    status.value = data.status || status.value
    artifacts.value = data.artifacts || artifacts.value
    yamlPath.value = data.yaml_path || yamlPath.value
    if (data.result) {
      const novelStore = useNovelStore()
      novelStore.setScriptResult(data.result)
    }
    return data
  }

  return {
    jobId, plan, steps, progress, message, status, events, yamlPath, artifacts,
    isRunning, isCompleted, isFailed,
    startJob, disconnect, reset, loadResult
  }
})
