<script setup lang="ts">
import { ref } from 'vue'

import type { EnvVariable } from '../../api/env'

interface Props {
  variable: EnvVariable
  revealedValue: string | null
  copiedName: string | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  reveal: [name: string]
  copy: [value: string, name: string]
}>()

const openEntry = ref<number | null>(null)

function toggleEntry(index: number): void {
  openEntry.value = openEntry.value === index ? null : index
}

function displayedValue(): string {
  return props.revealedValue ?? props.variable.value
}
</script>

<template>
  <tr class="env-row" data-testid="env-row">
    <th scope="row" class="name">{{ variable.name }}</th>
    <td class="value">
      <template v-if="variable.entries.length > 0">
        <div class="chips">
          <button
            v-for="(entry, index) in variable.entries"
            :key="entry.raw + '|' + entry.expanded + '|' + index"
            type="button"
            class="chip"
            data-testid="path-chip"
            :title="entry.expanded"
            @click="toggleEntry(index)"
          >
            {{ entry.raw }}
          </button>
        </div>
        <p v-if="openEntry !== null" class="path-detail" data-testid="path-detail">
          {{ variable.entries[openEntry]?.expanded }}
        </p>
      </template>
      <code v-else class="plain" data-testid="env-value">{{ displayedValue() }}</code>
      <span v-if="variable.is_secret" class="secret-badge">密钥</span>
    </td>
    <td>
      <button
        v-if="variable.is_secret"
        type="button"
        data-testid="toggle-reveal"
        @click="emit('reveal', variable.name)"
      >
        {{ revealedValue === null ? '显示' : '隐藏' }}
      </button>
    </td>
    <td>
      <button
        type="button"
        data-testid="copy-value"
        @click="emit('copy', displayedValue(), variable.name)"
      >
        {{ copiedName === variable.name ? '已复制' : '复制' }}
      </button>
    </td>
  </tr>
</template>

<style scoped>
.env-row th,
.env-row td {
  padding: 0.55rem 0.6rem;
  border-bottom: thin solid var(--border);
  vertical-align: top;
  text-align: left;
}

.name {
  font-family: var(--mono);
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--text-h);
  white-space: nowrap;
}

.value {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  align-items: baseline;
}

.plain {
  font-family: var(--mono);
  font-size: 0.8125rem;
  overflow-wrap: anywhere;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
}

.chip {
  padding: 0.1rem 0.4rem;
  border: thin solid var(--border);
  border-radius: var(--r-pill);
  background: var(--code-bg);
  font-family: var(--mono);
  font-size: 0.75rem;
}

.path-detail {
  flex-basis: 100%;
  margin: 0.2rem 0 0;
  font-family: var(--mono);
  font-size: 0.75rem;
  color: var(--text);
}

.secret-badge {
  padding: 0 0.35rem;
  border: thin solid var(--accent-border);
  border-radius: 0.25rem;
  font-size: 0.7rem;
}
</style>
