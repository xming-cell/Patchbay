<script setup lang="ts">
import type { EnvScope, EnvVariable } from '../../api/env'
import EnvPathEntries from './EnvPathEntries.vue'

interface Props {
  variable: EnvVariable
  scope: EnvScope
  revealedValue: string | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  copy: [value: string, name: string]
  openPath: [path: string]
}>()

function scopeLabel(): string {
  if (props.scope.source === 'wsl') {
    return `WSL: ${props.scope.distro || '未知发行版'}`
  }
  return props.scope.scope === 'machine' ? '系统变量' : '用户变量'
}

function registryType(): string {
  return props.variable.registry_type ?? '不适用（WSL）'
}

function expandedValue(): string {
  return props.variable.is_secret && props.revealedValue !== null
    ? props.revealedValue
    : props.variable.expanded_value
}

function displayedValue(): string {
  return props.revealedValue ?? props.variable.value
}
</script>

<template>
  <div class="details">
    <dl class="detail-grid">
      <div>
        <dt>完整值</dt>
        <dd><code>{{ displayedValue() }}</code></dd>
      </div>
      <div>
        <dt>范围</dt>
        <dd>{{ scopeLabel() }}</dd>
      </div>
      <div>
        <dt>注册表类型</dt>
        <dd>{{ registryType() }}</dd>
      </div>
      <div>
        <dt>展开值</dt>
        <dd><code>{{ expandedValue() }}</code></dd>
      </div>
    </dl>
    <EnvPathEntries
      v-if="variable.name.toUpperCase() === 'PATH'"
      :entries="variable.entries"
      display="table"
      @copy="emit('copy', $event, variable.name)"
      @open="emit('openPath', $event)"
    />
  </div>
</template>

<style scoped>
.detail-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--sp-3);
  margin: 0 0 var(--sp-3);
}

.detail-grid div {
  min-inline-size: 0;
}

.detail-grid dt {
  margin-block-end: var(--sp-1);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.detail-grid dd {
  margin: 0;
  overflow-wrap: anywhere;
  font-size: var(--fs-sm);
}

.detail-grid code {
  font-family: var(--font-mono);
}

@media (max-width: 40rem) {
  .detail-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
