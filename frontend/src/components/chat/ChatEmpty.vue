<script setup lang="ts">
import { FolderOpen, Settings2 } from 'lucide-vue-next'
import Button from '../ui/Button.vue'

withDefaults(
  defineProps<{
    title: string
    detail: string
    showConfig?: boolean
    showWorkspace?: boolean
  }>(),
  { showConfig: false, showWorkspace: false },
)

const emit = defineEmits<{ config: []; workspace: [] }>()
</script>

<template>
  <section class="chat-empty" aria-live="polite">
    <div class="empty-mark" aria-hidden="true">
      <Settings2 v-if="showConfig" :size="22" />
      <FolderOpen v-else :size="22" />
    </div>
    <h1>{{ title }}</h1>
    <p class="empty-detail">{{ detail }}</p>
    <Button v-if="showConfig" variant="ghost" @click="emit('config')">打开配置</Button>
    <Button
      v-else-if="showWorkspace"
      variant="primary"
      @click="emit('workspace')"
    >
      <FolderOpen :size="16" />
      <span>选择工作区</span>
    </Button>
  </section>
</template>

<style scoped>
.chat-empty {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--sp-3);
  min-block-size: 0;
  overflow: auto;
  padding: var(--sp-6) var(--sp-5);
  text-align: center;
}

.empty-mark {
  display: grid;
  place-items: center;
  inline-size: var(--sp-7);
  block-size: var(--sp-7);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface-2);
  color: var(--text-dim);
}

.chat-empty h1 {
  font-size: var(--fs-xl);
  line-height: 1.3;
}

.empty-detail {
  max-inline-size: 34rem;
  color: var(--text-dim);
  line-height: 1.6;
}
</style>
