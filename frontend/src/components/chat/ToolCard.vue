<script setup lang="ts">
import { computed } from 'vue'
import { ChevronRight, Wrench } from 'lucide-vue-next'
import type { ToolCall } from '../../stores/chatEvents'

const props = defineProps<{ call: ToolCall }>()

function firstString(input: Record<string, unknown>, keys: string[]): string | null {
  for (const key of keys) {
    const value = input[key]
    if (typeof value === 'string' && value.trim().length > 0) {
      return value
    }
  }
  return null
}

const summary = computed(() => {
  const preferred = firstString(props.call.input, [
    'file_path',
    'path',
    'command',
    'query',
    'description',
  ])
  const text = preferred ?? props.call.name
  return text.length > 80 ? text.slice(0, 77) + '…' : text
})

const inputText = computed(() => {
  try {
    return JSON.stringify(props.call.input, null, 2)
  } catch {
    return String(props.call.input)
  }
})

const resultText = computed(() => props.call.result ?? '')
const hasResult = computed(() => props.call.result !== null)
</script>

<template>
  <details class="tool-card" :class="{ 'tool-error': call.isError }">
    <summary class="tool-summary">
      <ChevronRight :size="15" class="tool-chevron" />
      <Wrench :size="15" class="tool-icon" />
      <span class="tool-name">{{ call.name }}</span>
      <span class="tool-brief">{{ summary }}</span>
      <span v-if="call.running" class="tool-status">运行中</span>
      <span v-else-if="call.isError" class="tool-status tool-status-error">失败</span>
    </summary>
    <div class="tool-body">
      <div class="tool-section">
        <div class="tool-label">输入</div>
        <pre>{{ inputText }}</pre>
      </div>
      <div v-if="hasResult" class="tool-section">
        <div class="tool-label">结果</div>
        <pre>{{ resultText }}</pre>
      </div>
    </div>
  </details>
</template>

<style scoped>
.tool-card {
  align-self: stretch;
  max-inline-size: min(46rem, 92%);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface);
}

.tool-summary {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-2) var(--sp-3);
  cursor: pointer;
  list-style: none;
  font-size: var(--fs-sm);
}

.tool-summary::-webkit-details-marker {
  display: none;
}

.tool-chevron {
  color: var(--text-dim);
  transition: transform 120ms ease;
  flex: 0 0 auto;
}

.tool-card[open] .tool-chevron {
  transform: rotate(90deg);
}

.tool-icon {
  color: var(--text-dim);
  flex: 0 0 auto;
}

.tool-name {
  font-weight: 600;
  flex: 0 0 auto;
}

.tool-brief {
  min-inline-size: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text-dim);
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
}

.tool-status {
  margin-inline-start: auto;
  color: var(--text-dim);
  font-size: var(--fs-xs);
  flex: 0 0 auto;
}

.tool-status-error,
.tool-error .tool-name {
  color: var(--danger);
}

.tool-body {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  padding: 0 var(--sp-3) var(--sp-3);
}

.tool-label {
  margin-block-end: var(--sp-1);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.tool-body pre {
  max-block-size: 16rem;
  margin: 0;
  padding: var(--sp-2);
  border-radius: var(--r-sm);
  background: var(--code-bg);
  overflow: auto;
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
</style>
