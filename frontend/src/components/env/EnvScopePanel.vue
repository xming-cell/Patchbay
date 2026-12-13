<script setup lang="ts">
import { ref } from 'vue'

import type { EnvScope, EnvVariable } from '../../api/env'
import EnvVarRow from './EnvVarRow.vue'

interface Props {
  scope: EnvScope
  scopeKey: string
  variables: EnvVariable[]
  revealed: Record<string, string>
  copiedName: string | null
}

defineProps<Props>()

const emit = defineEmits<{
  reveal: [name: string]
  copy: [value: string, name: string]
  openPath: [path: string]
}>()

const expandedName = ref<string | null>(null)

function isExpanded(name: string): boolean {
  return expandedName.value === name
}

function toggle(name: string): void {
  expandedName.value = isExpanded(name) ? null : name
}
</script>

<template>
  <section class="scope-panel">
    <p
      v-for="warning in scope.warnings"
      :key="warning"
      class="scope-warning"
      data-testid="scope-warning"
    >
      {{ warning }}
    </p>
    <section class="table-card" :aria-label="scope.scope + ' 环境变量表'">
      <div class="table-wrap">
        <table class="env-table" data-testid="env-table">
          <thead>
            <tr>
              <th scope="col">名称</th>
              <th scope="col">值</th>
              <th scope="col"><span class="visually-hidden">操作</span></th>
            </tr>
          </thead>
          <tbody>
            <EnvVarRow
              v-for="variable in variables"
              :key="scopeKey + ':' + variable.name"
              :variable="variable"
              :scope="scope"
              :expanded="isExpanded(variable.name)"
              :revealed-value="revealed[scopeKey + ':' + variable.name] ?? null"
              :copied-name="copiedName"
              @toggle="toggle"
              @reveal="emit('reveal', $event)"
              @copy="(value, name) => emit('copy', value, name)"
              @open-path="emit('openPath', $event)"
            />
          </tbody>
        </table>
      </div>
    </section>
  </section>
</template>

<style scoped>
.scope-panel {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-block-size: 0;
  gap: var(--sp-2);
}

.table-card {
  flex: 1;
  min-block-size: 0;
  overflow: hidden;
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface);
}

.table-wrap {
  inline-size: 100%;
  max-block-size: calc(100vh - 19rem);
  overflow: auto;
}

.env-table {
  inline-size: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  font-size: var(--fs-sm);
}

.env-table thead th {
  position: sticky;
  inset-block-start: 0;
  z-index: 1;
  block-size: var(--row-h-lg);
  padding-inline: var(--sp-3);
  border-block-end: var(--bw) solid var(--border);
  background: var(--surface-2);
  color: var(--text-dim);
  font-size: var(--fs-xs);
  font-weight: 500;
  text-align: start;
}

.env-table th:first-child {
  inline-size: var(--pane-list-w);
}

.env-table th:last-child {
  inline-size: calc(var(--row-h-lg) + var(--row-h-lg));
}

.scope-warning {
  margin: 0;
  padding: var(--sp-2) var(--sp-3);
  border-inline-start: calc(var(--bw) * 3) solid var(--accent-border);
  background: var(--surface-2);
  color: var(--text);
  font-size: var(--fs-sm);
}

.visually-hidden {
  position: absolute;
  inline-size: var(--bw);
  block-size: var(--bw);
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}
</style>
