<script setup lang="ts">
import Dialog from '../ui/Dialog.vue'
import Button from '../ui/Button.vue'
import { useShellStore } from '../../stores/shell'

defineEmits<{
  close: []
}>()

const shell = useShellStore()
</script>

<template>
  <Dialog
    :open="true"
    variant="drawer"
    size="settings"
    title="设置"
    @close="$emit('close')"
  >
    <div class="settings-body">
      <h2>设置</h2>
      <p>偏好设置还没实现。当前可以先管理 AI 配置。</p>
      <Button variant="primary" @click="shell.openConfig">打开配置</Button>
    </div>
  </Dialog>
</template>

<style scoped>
.settings-body {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--sp-3);
}

.settings-body h2 {
  font-size: var(--fs-lg);
}

.settings-body p {
  color: var(--text-dim);
  line-height: 1.6;
}
</style>
