<script setup lang="ts">
import { computed, ref } from 'vue'

const props = withDefaults(
  defineProps<{
    value: unknown
    label?: string
  }>(),
  { label: 'JSON' },
)

const COLLAPSE_LINES = 20

const expanded = ref(false)
const copied = ref(false)

const text = computed(() => JSON.stringify(props.value, null, 2) ?? '')
const lines = computed(() => text.value.split('\n'))
const collapsible = computed(() => lines.value.length > COLLAPSE_LINES)
const visibleText = computed(() => {
  if (!collapsible.value || expanded.value) {
    return text.value
  }
  return lines.value.slice(0, COLLAPSE_LINES).join('\n') + '\n…'
})

async function copy(): Promise<void> {
  try {
    await navigator.clipboard.writeText(text.value)
    copied.value = true
    window.setTimeout(() => {
      copied.value = false
    }, 1500)
  } catch {
    copied.value = false
  }
}
</script>

<template>
  <div class="json-viewer" data-testid="json-viewer">
    <div class="json-toolbar">
      <span class="json-label">{{ props.label }}</span>
      <span class="json-meta">{{ lines.length }} 行</span>
      <button type="button" data-testid="json-copy" @click="copy">
        {{ copied ? '已复制' : '复制' }}
      </button>
    </div>
    <pre class="json-body"><code>{{ visibleText }}</code></pre>
    <button
      v-if="collapsible"
      type="button"
      class="json-toggle"
      data-testid="json-toggle"
      @click="expanded = !expanded"
    >
      {{ expanded ? '收起' : '展开全部' }}
    </button>
  </div>
</template>

<style scoped>
.json-viewer {
  overflow: hidden;
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--code-bg);
}

.json-toolbar {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-1) var(--sp-2);
  border-block-end: var(--bw) solid var(--border);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.json-label {
  overflow: hidden;
  font-family: var(--font-mono);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.json-toolbar button {
  min-block-size: var(--sp-6);
  margin-inline-start: auto;
  padding-inline: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  background: var(--surface);
  color: var(--text);
  font-size: var(--fs-xs);
}

.json-body {
  max-block-size: var(--code-max-h);
  margin: 0;
  padding: var(--sp-2);
  overflow: auto;
  color: var(--text);
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
  line-height: 1.45;
  white-space: pre;
}

.json-toggle {
  display: block;
  inline-size: 100%;
  padding: var(--sp-1);
  border: 0;
  border-block-start: var(--bw) solid var(--border);
  background: var(--surface);
  color: var(--text-dim);
  font-size: var(--fs-xs);
  transition: color var(--dur-fast) ease;
}

.json-toggle:hover {
  color: var(--text);
}
</style>
