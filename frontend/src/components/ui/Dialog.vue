<script setup lang="ts">
defineOptions({ name: 'UiDialog' })
import { nextTick, onBeforeUnmount, ref, useId, watch } from 'vue'
import { X } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    open: boolean
    title: string
    variant?: 'drawer' | 'center'
    size?: 'config' | 'settings' | 'center' | 'port'
    closeLabel?: string
  }>(),
  {
    variant: 'drawer',
    size: 'config',
    closeLabel: '关闭',
  },
)

const emit = defineEmits<{
  close: []
}>()

const titleId = useId()
const panel = ref<HTMLElement | null>(null)

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && props.open) {
    event.stopPropagation()
    emit('close')
  }
}

watch(
  () => props.open,
  async (open) => {
    if (open) {
      document.addEventListener('keydown', onKeydown)
      await nextTick()
      panel.value?.focus()
      return
    }
    document.removeEventListener('keydown', onKeydown)
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <div v-if="open" class="dialog-backdrop" @click.self="emit('close')">
    <section
      ref="panel"
      class="dialog-panel"
      :class="[`dialog-${variant}`, `dialog-${size}`]"
      role="dialog"
      aria-modal="true"
      :aria-labelledby="titleId"
      tabindex="-1"
    >
      <header class="dialog-head">
        <div :id="titleId" class="dialog-title">
          <slot name="title">{{ title }}</slot>
        </div>
        <button
          type="button"
          class="dialog-close"
          :title="closeLabel"
          :aria-label="closeLabel"
          @click="emit('close')"
        >
          <X :size="16" />
        </button>
      </header>
      <div class="dialog-body">
        <slot />
      </div>
      <footer v-if="$slots.footer" class="dialog-foot">
        <slot name="footer" />
      </footer>
    </section>
  </div>
</template>

<style scoped>
.dialog-backdrop {
  position: fixed;
  inset: 0;
  z-index: 40;
  display: flex;
  background: var(--overlay);
}

.dialog-panel {
  display: flex;
  flex-direction: column;
  min-block-size: 0;
  background: var(--surface);
  color: var(--text);
}

.dialog-panel:focus {
  outline: none;
}

.dialog-drawer {
  block-size: 100%;
  inline-size: 100%;
  margin-inline-start: auto;
  border-inline-start: var(--bw) solid var(--border);
  box-shadow: var(--shadow-overlay);
}

.dialog-config {
  max-inline-size: var(--config-drawer-w);
}

.dialog-settings {
  max-inline-size: 28rem;
}

.dialog-center {
  inline-size: min(32rem, calc(100% - var(--sp-6)));
  max-block-size: calc(100% - var(--sp-6));
  margin: auto;
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  box-shadow: var(--shadow-overlay);
}

.dialog-port {
  inline-size: var(--port-drawer-w);
  max-inline-size: 100%;
}

.dialog-head {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  block-size: var(--topbar-h);
  padding-inline: var(--sp-4);
  border-block-end: var(--bw) solid var(--border);
  flex: 0 0 auto;
}

.dialog-title {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  min-inline-size: 0;
  font-size: var(--fs-base);
  font-weight: 600;
}

.dialog-close {
  display: grid;
  place-items: center;
  inline-size: var(--control-h);
  block-size: var(--control-h);
  margin-inline-start: auto;
  padding: 0;
  border: 0;
  border-radius: var(--r-md);
  background: transparent;
  color: var(--text-dim);
  flex: 0 0 auto;
}

.dialog-close:hover {
  background: var(--surface-2);
  color: var(--text);
}

.dialog-body {
  flex: 1 1 auto;
  min-block-size: 0;
  overflow: auto;
  padding: var(--sp-5) var(--sp-4);
}

.dialog-foot {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-3) var(--sp-4);
  border-block-start: var(--bw) solid var(--border);
  flex: 0 0 auto;
}

@media (max-width: 56.25rem) {
  .dialog-drawer {
    max-inline-size: 100%;
  }
}

@media (min-width: 64.001rem) {
  .dialog-config {
    max-inline-size: var(--config-drawer-w);
  }
}

@media (min-width: 56.25rem) and (max-width: 64rem) {
  .dialog-config {
    max-inline-size: var(--config-drawer-w-md);
  }
}
</style>
