<script setup lang="ts">
defineOptions({ name: 'UiDangerConfirmDialog' })

import Dialog from './Dialog.vue'

const props = withDefaults(
  defineProps<{
    open: boolean
    title: string
    description?: string
    confirmLabel: string
    cancelLabel?: string
    busy?: boolean
    cancelTestId?: string
    confirmTestId?: string
    busyLabel?: string
  }>(),
  {
    cancelLabel: '取消',
    busy: false,
    cancelTestId: undefined,
    confirmTestId: undefined,
    busyLabel: '处理中…',
    description: '',
  },
)

const emit = defineEmits<{
  cancel: []
  confirm: []
}>()

function onClose(): void {
  if (!props.busy) {
    emit('cancel')
  }
}
</script>

<template>
  <Dialog
    :open="open"
    :title="title"
    variant="center"
    size="center"
    @close="onClose"
  >
    <div class="confirm">
      <p v-if="description" class="warning">{{ description }}</p>
      <slot />
    </div>

    <template #footer>
      <button
        type="button"
        :data-testid="cancelTestId"
        :disabled="busy"
        @click="emit('cancel')"
      >
        {{ cancelLabel }}
      </button>
      <button
        type="button"
        class="danger"
        :data-testid="confirmTestId"
        :disabled="busy"
        @click="emit('confirm')"
      >
        {{ busy ? busyLabel : confirmLabel }}
      </button>
    </template>
  </Dialog>
</template>

<style scoped>
.confirm {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
}

.warning {
  margin: 0;
  padding: var(--sp-2) var(--sp-3);
  border-inline-start: calc(var(--bw) * 3) solid var(--danger);
  background: var(--surface-2);
  line-height: 1.6;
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
