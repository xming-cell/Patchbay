import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useShellStore = defineStore('shell', () => {
  const railExpanded = ref(false)
  const configOpen = ref(false)
  const settingsOpen = ref(false)

  function toggleRail(): void {
    railExpanded.value = !railExpanded.value
  }

  function openConfig(): void {
    settingsOpen.value = false
    configOpen.value = true
  }

  function closeConfig(): void {
    configOpen.value = false
  }

  function openSettings(): void {
    configOpen.value = false
    settingsOpen.value = true
  }

  function closeSettings(): void {
    settingsOpen.value = false
  }

  return {
    railExpanded,
    configOpen,
    settingsOpen,
    toggleRail,
    openConfig,
    closeConfig,
    openSettings,
    closeSettings,
  }
})
