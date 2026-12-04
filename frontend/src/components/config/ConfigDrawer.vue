<script setup lang="ts">
import Dialog from '../ui/Dialog.vue'
import ToolLogo from '../shell/ToolLogo.vue'
import ConfigView from '../../views/ConfigView.vue'
import { claudeCodeTool } from '../../modules/tools'

defineEmits<{
  close: []
}>()
</script>

<template>
  <Dialog
    :open="true"
    variant="drawer"
    size="config"
    title="配置"
    @close="$emit('close')"
  >
    <template #title>
      <ToolLogo :tool="claudeCodeTool" size="md" />
      <span>{{ claudeCodeTool.name }}</span>
      <span class="drawer-sub">配置</span>
    </template>
    <ConfigView />
  </Dialog>
</template>

<style scoped>
.drawer-sub {
  color: var(--text-dim);
  font-weight: 400;
}
</style>
