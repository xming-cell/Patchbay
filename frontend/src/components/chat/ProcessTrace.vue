<script setup lang="ts">
import { computed } from 'vue'
import MessageBubble from './MessageBubble.vue'
import ToolCard from './ToolCard.vue'
import type { ChatMessage, TranscriptItem } from '../../stores/chatEvents'

const props = defineProps<{
  trace: TranscriptItem[]
  live: boolean
  answer: ChatMessage | null
}>()

const toolNames = computed(() => {
  const names: string[] = []
  for (const item of props.trace) {
    if (item.kind === 'tool' && !names.includes(item.call.name)) {
      names.push(item.call.name)
    }
  }
  return names
})

const summary = computed(() => {
  const hasThinking = props.trace.some((item) => item.kind === 'thinking')
  const toolCount = props.trace.filter((item) => item.kind === 'tool').length
  const parts: string[] = []
  if (hasThinking) {
    parts.push('已思考')
  }
  if (toolCount > 0) {
    parts.push(`调用 ${toolCount} 个工具`)
  }
  const label = parts.join('并')
  if (toolNames.value.length === 0) {
    return label
  }
  return `${label}：${toolNames.value.join('、')}`
})
</script>

<template>
  <details v-if="!live" class="trace">
    <summary class="trace-summary">
      <span class="trace-label">{{ summary }}</span>
    </summary>
    <div class="trace-body">
      <template v-for="item in trace" :key="item.id">
        <div v-if="item.kind === 'thinking'" class="thinking">
          <span class="thinking-label">思考</span>
          <p class="thinking-text">{{ item.text }}</p>
        </div>
        <MessageBubble
          v-else-if="item.kind === 'message'"
          :role="item.role"
          :text="item.text"
        />
        <ToolCard v-else :call="item.call" />
      </template>
    </div>
  </details>
  <div v-else class="trace-live">
    <template v-for="item in trace" :key="item.id">
      <div v-if="item.kind === 'thinking'" class="thinking">
        <span class="thinking-label">思考</span>
        <p class="thinking-text">{{ item.text }}</p>
      </div>
      <MessageBubble
        v-else-if="item.kind === 'message'"
        :role="item.role"
        :text="item.text"
      />
      <ToolCard v-else :call="item.call" />
    </template>
  </div>
  <MessageBubble v-if="answer" role="assistant" :text="answer.text" />
</template>

<style scoped>
.trace {
  min-inline-size: 0;
}

.trace-summary {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-1) var(--sp-2);
  border-radius: var(--r-sm);
  color: var(--text-dim);
  cursor: pointer;
  font-size: var(--fs-xs);
  list-style: none;
  user-select: none;
}

.trace-summary::-webkit-details-marker {
  display: none;
}

.trace-summary:hover {
  color: var(--text);
}

.trace-label::before {
  content: '▸';
  display: inline-block;
  inline-size: 0.75em;
  margin-inline-end: var(--sp-1);
}

.trace[open] .trace-label::before {
  content: '▾';
}

.trace-body {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  margin-block-start: var(--sp-2);
  padding-inline-start: var(--sp-3);
  border-inline-start: var(--bw) solid var(--border);
}

.trace-live {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}

.thinking {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
  padding: var(--sp-2) var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface);
}

.thinking-label {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.thinking-text {
  margin: 0;
  color: var(--text-dim);
  font-size: var(--fs-sm);
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
</style>
