<script setup lang="ts">
import type { EnvScope, EnvVariable } from '../../api/env'
import EnvPathEntries from './EnvPathEntries.vue'
import EnvVariableDetails from './EnvVariableDetails.vue'

interface Props {
  variable: EnvVariable
  scope: EnvScope
  revealedValue: string | null
  copiedName: string | null
  expanded: boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{
  toggle: [name: string]
  reveal: [name: string]
  copy: [value: string, name: string]
  openPath: [path: string]
}>()

function displayedValue(): string {
  return props.revealedValue ?? props.variable.value
}
</script>

<template>
  <tr class="env-row" data-testid="env-row">
    <th scope="row" class="name-cell">
      <code :title="variable.name">{{ variable.name }}</code>
      <span v-if="variable.is_secret" class="secret-badge">密钥</span>
    </th>
    <td class="value-cell">
      <EnvPathEntries
        v-if="variable.name.toUpperCase() === 'PATH'"
        :entries="variable.entries"
        display="summary"
        :expanded="expanded"
        @toggle="emit('toggle', variable.name)"
      />
      <code v-else class="value" :title="displayedValue()">{{ displayedValue() }}</code>
    </td>
    <td class="action-cell">
      <button
        v-if="variable.is_secret"
        type="button"
        class="icon-button"
        :aria-label="revealedValue === null ? `显示 ${variable.name}` : `隐藏 ${variable.name}`"
        :title="revealedValue === null ? '显示密钥' : '隐藏密钥'"
        data-testid="toggle-reveal"
        @click="emit('reveal', variable.name)"
      >
        {{ revealedValue === null ? '◉' : '◎' }}
      </button>
      <button
        type="button"
        class="icon-button"
        :aria-label="`复制 ${variable.name}`"
        :title="copiedName === variable.name ? '已复制' : '复制完整值'"
        :disabled="variable.is_secret && revealedValue === null"
        data-testid="copy-value"
        @click="emit('copy', displayedValue(), variable.name)"
      >
        {{ copiedName === variable.name ? '✓' : '⧉' }}
      </button>
      <button
        type="button"
        class="icon-button"
        :aria-label="expanded ? `收起 ${variable.name} 详情` : `展开 ${variable.name} 详情`"
        :title="expanded ? '收起详情' : '展开详情'"
        data-testid="env-expand-row"
        :aria-expanded="expanded"
        @click="emit('toggle', variable.name)"
      >
        {{ expanded ? '⌃' : '⌄' }}
      </button>
    </td>
  </tr>
  <tr v-if="expanded" class="detail-row" data-testid="env-row-details">
    <td colspan="3">
      <EnvVariableDetails
        :variable="variable"
        :scope="scope"
        :revealed-value="revealedValue"
        @copy="(value, name) => emit('copy', value, name)"
        @open-path="emit('openPath', $event)"
      />
    </td>
  </tr>
</template>

<style scoped>
.env-row {
  block-size: var(--row-h-lg);
}

.env-row th,
.env-row td {
  block-size: var(--row-h-lg);
  padding: 0 var(--sp-3);
  border-block-end: var(--bw) solid var(--border);
  text-align: start;
  vertical-align: middle;
}

.name-cell {
  inline-size: var(--pane-list-w);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.name-cell code,
.value {
  font-family: var(--font-mono);
  font-size: var(--fs-sm);
}

.secret-badge {
  margin-inline-start: var(--sp-2);
  padding-inline: var(--sp-1);
  border: var(--bw) solid var(--accent-border);
  border-radius: var(--r-sm);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.value-cell {
  min-inline-size: 0;
  overflow: hidden;
}

.value {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.action-cell {
  inline-size: calc(var(--row-h-lg) + var(--row-h-lg));
  white-space: nowrap;
}

.icon-button {
  inline-size: var(--sp-6);
  block-size: var(--sp-6);
  margin-inline-start: var(--sp-1);
  padding: 0;
  border: 0;
  border-radius: var(--r-sm);
  background: transparent;
  color: var(--text);
}

.icon-button:hover:not(:disabled) {
  background: var(--surface-2);
}

.icon-button:disabled {
  opacity: 0.4;
}

.detail-row > td {
  padding: var(--sp-3);
  border-block-end: var(--bw) solid var(--border);
  background: var(--surface-2);
}

@media (max-width: 40rem) {
  .name-cell {
    inline-size: 9rem;
  }

  .env-row th,
  .env-row td {
    padding-inline: var(--sp-2);
  }
}
</style>
