<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { RouterView } from 'vue-router'
import NavRail from './NavRail.vue'
import TokenGate from './TokenGate.vue'
import ConfigDrawer from '../config/ConfigDrawer.vue'
import SettingsDrawer from '../settings/SettingsDrawer.vue'
import { clearUnauthorized, isUnauthorized, onUnauthorizedChange } from '../../api/session'
import { useShellStore } from '../../stores/shell'

const shell = useShellStore()
const unauthorized = ref(isUnauthorized())
const epoch = ref(0)
let stopWatching: (() => void) | null = null

onMounted(() => {
  stopWatching = onUnauthorizedChange((value) => {
    unauthorized.value = value
  })
})

onBeforeUnmount(() => {
  stopWatching?.()
})

function unlock(): void {
  clearUnauthorized()
  unauthorized.value = false
  epoch.value += 1
}
</script>

<template>
  <div class="shell" :class="{ 'rail-expanded': shell.railExpanded }">
    <NavRail />
    <div class="shell-main">
      <TokenGate v-if="unauthorized" @unlock="unlock" />
      <RouterView v-else :key="epoch" />
    </div>
    <ConfigDrawer v-if="shell.configOpen" @close="shell.closeConfig" />
    <SettingsDrawer v-if="shell.settingsOpen" @close="shell.closeSettings" />
  </div>
</template>

<style scoped>
.shell {
  display: grid;
  grid-template-columns: var(--rail-w) minmax(0, 1fr);
  block-size: 100vh;
  background: var(--bg);
}

.shell.rail-expanded {
  grid-template-columns: var(--rail-w-expanded) minmax(0, 1fr);
}

.shell-main {
  min-inline-size: 0;
  block-size: 100vh;
  overflow: auto;
}

@media (max-width: 56.25rem) {
  .shell,
  .shell.rail-expanded {
    grid-template-columns: var(--rail-w) minmax(0, 1fr);
  }

  .shell-main {
    grid-column: 2;
  }
}
</style>
