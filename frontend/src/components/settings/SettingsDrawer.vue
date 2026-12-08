<script setup lang="ts">
import { onMounted, ref } from 'vue'
import Button from '../ui/Button.vue'
import Dialog from '../ui/Dialog.vue'
import { fetchAppVersion } from '../../api/app'
import { useShellStore } from '../../stores/shell'

defineEmits<{
  close: []
}>()

const shell = useShellStore()
const version = ref<string | null>(null)
const packaged = ref(false)

onMounted(async () => {
  try {
    const info = await fetchAppVersion()
    version.value = info.version
    packaged.value = info.packaged
  } catch {
    version.value = null
    packaged.value = false
  }
})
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
      <section v-if="packaged" class="settings-section">
        <h3>关于</h3>
        <p class="settings-version">版本 {{ version }}</p>
        <p class="settings-hint">退出请用左侧导航底部的「退出」按钮。</p>
      </section>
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

.settings-section {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--sp-2);
  inline-size: 100%;
  padding-block-start: var(--sp-4);
  border-block-start: var(--bw) solid var(--border);
}

.settings-section h3 {
  font-size: var(--fs-base);
}

.settings-hint {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}
</style>
