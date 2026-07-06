import { ref, watch } from 'vue'
import { defineStore } from 'pinia'
import { useDark, useToggle } from '@vueuse/core'

export const useUIStore = defineStore('ui', () => {
  const activeTab = ref('analyze')
  const sidebarCollapsed = ref(false)
  const isDark = useDark()
  const toggleDark = useToggle(isDark)

  function switchTab(name) {
    activeTab.value = name
  }

  function toggleSidebar() {
    sidebarCollapsed.value = !sidebarCollapsed.value
  }

  return { activeTab, sidebarCollapsed, isDark, switchTab, toggleSidebar, toggleDark }
})
