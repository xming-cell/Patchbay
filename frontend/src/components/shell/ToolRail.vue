<script setup lang="ts">
import { tools } from '../../modules/tools'
import ToolLogo from './ToolLogo.vue'

defineProps<{
  selectedId: string
}>()

defineEmits<{
  select: [id: string]
}>()
</script>

<template>
  <aside class="tool-rail" aria-label="工具">
    <p class="rail-heading">工具</p>
    <button
      v-for="tool in tools"
      :key="tool.id"
      type="button"
      class="tool-item"
      :class="{ active: tool.id === selectedId }"
      :aria-pressed="tool.id === selectedId"
      :title="tool.name"
      @click="$emit('select', tool.id)"
    >
      <ToolLogo :tool="tool" size="md" />
      <span class="tool-name">{{ tool.name }}</span>
    </button>
  </aside>
</template>

<style scoped>
.tool-rail {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  inline-size: var(--tool-w);
  flex: 0 0 var(--tool-w);
  padding: var(--sp-4) var(--sp-3);
  border-inline-end: var(--bw) solid var(--border);
  background: var(--bg);
}

.rail-heading {
  color: var(--text-dim);
  font-size: var(--fs-xs);
  padding-inline: var(--sp-2);
}

.tool-item {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  inline-size: 100%;
  block-size: var(--control-h);
  padding-inline: var(--sp-2);
  border: var(--bw) solid transparent;
  border-radius: var(--r-md);
  background: transparent;
  color: var(--text-dim);
  text-align: start;
}

.tool-item:hover {
  background: var(--surface-2);
  color: var(--text);
}

.tool-item.active {
  border-color: var(--border);
  background: var(--surface-2);
  color: var(--text);
}

.tool-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
