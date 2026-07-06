import { ref, reactive } from 'vue'
import { defineStore } from 'pinia'

export const useConvertStore = defineStore('convert', () => {
  const config = reactive({
    provider: 'deepseek',
    model: 'deepseek-chat',
    apiKey: '',
    actStructure: '三幕',
    title: '',
    author: ''
  })

  const isConverting = ref(false)
  const error = ref('')

  function reset() {
    isConverting.value = false
    error.value = ''
  }

  return { config, isConverting, error, reset }
})
