<script setup lang="ts">
import Dialog from '../ui/Dialog.vue'

defineProps<{ open: boolean; busy?: boolean; port?: number | null }>()

const emit = defineEmits<{
  cancel: []
  confirm: []
}>()
</script>

<template>
  <Dialog
    :open="open"
    :title="port == null ? '退出 Patchbay？' : '退出并释放端口 ' + port + '？'"
    variant="center"
    size="center"
    @close="emit('cancel')"
  >
    <div class="quit" data-testid="quit-dialog">
      <p class="warning">
        退出后 Patchbay 会立即关闭，<strong>进行中的对话会中断</strong>；占用端口的服务也会停止监听。
      </p>
      <p class="hint">已保存的配置和历史记录不受影响，下次启动时它们仍然可用。</p>
    </div>

    <template #footer>
      <button type="button" data-testid="quit-cancel" :disabled="busy" @click="emit('cancel')">
        取消
      </button>
      <button
        type="button"
        class="danger"
        data-testid="quit-confirm"
        :disabled="busy"
        @click="emit('confirm')"
      >
        {{ busy ? '正在退出…' : '退出并释放' }}
      </button>
    </template>
  </Dialog>
</template>

<style scoped>
.quit {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
}

.warning,
.hint {
  margin: 0;
  line-height: 1.6;
}

.warning {
  padding: var(--sp-2) var(--sp-3);
  border-inline-start: calc(var(--bw) * 3) solid var(--danger);
  background: var(--surface-2);
}

.hint {
  color: var(--text-dim);
  font-size: var(--fs-sm);
}

button {
  padding: 0 var(--sp-3);
  block-size: var(--control-h);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
  color: var(--text);
}

button.danger {
  border-color: var(--danger);
  background: transparent;
  color: var(--danger);
}

button.danger:hover:not(:disabled) {
  background: var(--danger);
  color: var(--bg);
}

button:disabled {
  opacity: 0.45;
}

button:last-child {
  margin-inline-start: auto;
}
</style>
