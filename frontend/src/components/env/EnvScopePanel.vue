<script setup lang="ts">
import { computed } from 'vue'

import type { EnvScope } from '../../api/env'
import EnvVarRow from './EnvVarRow.vue'

interface Props {
  scope: EnvScope
  scopeKey: string
  search: string
  revealed: Record<string, string>
  copiedName: string | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  reveal: [name: string]
  copy: [value: string, name: string]
}>()

const scopeLabel = computed(() => {
  if (props.scope.source === 'wsl') {
    return 'WSL: ' + (props.scope.distro || '未知发行版')
  }
  return props.scope.scope === 'user' ? '用户变量' : '系统变量'
})

const filtered = computed(() => {
  const query = props.search.trim().toLowerCase()
  if (query === '') {
    return props.scope.variables
  }
  return props.scope.variables.filter((variable) => variable.name.toLowerCase().includes(query))
})
</script>

<template>
  <section class="scope-panel">
    <p v-for="warning in scope.warnings" :key="warning" class="warn" data-testid="scope-warning">
      {{ warning }}
    </p>
    <p v-if="filtered.length === 0" class="empty" data-testid="scope-empty">
      没有匹配的变量。
    </p>
    <table v-else class="env-table">
      <thead>
        <tr>
          <th scope="col">名称</th>
          <th scope="col">值</th>
          <th scope="col">操作</th>
          <th scope="col"><span class="visually-hidden">复制</span></th>
        </tr>
      </thead>
      <tbody>
        <EnvVarRow
          v-for="variable in filtered"
          :key="scopeKey + ':' + variable.name"
          :variable="variable"
          :revealed-value="revealed[scopeKey + ':' + variable.name] ?? null"
          :copied-name="copiedName"
          @reveal="emit('reveal', $event)"
          @copy="(value, name) => emit('copy', value, name)"
        />
      </tbody>
    </table>
    <p class="source-note">来源：{{ scopeLabel }}（只读）</p>
  </section>
</template>

<style scoped>
.scope-panel {
  margin-top: 1rem;
}

.env-table {
  width: 100%;
  border-collapse: collapse;
}

.env-table thead th {
  padding: 0.4rem 0.6rem;
  border-bottom: thin solid var(--border);
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--text);
  text-align: left;
}

.warn {
  margin: 0.5rem 0;
  padding: 0.4rem 0.6rem;
  border-inline-start: 0.18rem solid var(--accent-border);
  font-size: 0.8125rem;
}

.empty {
  margin: 0.75rem 0;
  color: var(--text);
  font-size: 0.875rem;
}

.source-note {
  margin: 0.6rem 0 0;
  font-size: 0.75rem;
  color: var(--text);
}

.visually-hidden {
  position: absolute;
  width: var(--bw);
  height: var(--bw);
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}
</style>
