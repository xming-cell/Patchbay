<script setup lang="ts">
import type { PathEntry } from '../../api/env'

interface Props {
  entries: PathEntry[]
  display: 'summary' | 'table'
  expanded?: boolean
}

const props = withDefaults(defineProps<Props>(), { expanded: false })

const emit = defineEmits<{
  toggle: []
  copy: [value: string]
  open: [path: string]
}>()

function summary(): string {
  const duplicates = props.entries.filter((entry) => entry.duplicate).length
  const missing = props.entries.filter((entry) => entry.exists === false).length
  const unknown = props.entries.filter((entry) => entry.exists === null).length
  return [
    `${props.entries.length} 项`,
    `${duplicates} 重复`,
    `${missing} 缺失`,
    `${unknown} 未知`,
  ].join(' · ')
}

function existenceLabel(entry: PathEntry): string {
  if (entry.exists === null) {
    return '未知'
  }
  return entry.exists ? '存在' : '缺失'
}
</script>

<template>
  <button
    v-if="display === 'summary'"
    type="button"
    class="path-summary"
    data-testid="env-path-summary"
    :aria-expanded="expanded"
    @click="emit('toggle')"
  >
    <span>{{ summary() }}</span>
    <span class="summary-action">{{ expanded ? '收起' : '展开' }}</span>
  </button>
  <table v-else class="path-table" data-testid="env-path-table">
    <thead>
      <tr>
        <th scope="col">#</th>
        <th scope="col">目录</th>
        <th scope="col">状态</th>
        <th scope="col">操作</th>
      </tr>
    </thead>
    <tbody>
      <tr v-if="entries.length === 0">
        <td colspan="4" class="empty-path">PATH 为空。</td>
      </tr>
      <tr
        v-for="(entry, index) in entries"
        :key="`${index}:${entry.raw}`"
        data-testid="path-entry-row"
      >
        <td class="entry-index">{{ index + 1 }}</td>
        <td class="entry-path">
          <code :title="entry.expanded">{{ entry.expanded }}</code>
        </td>
        <td>
          <span v-if="entry.duplicate" class="entry-status">重复</span>
          <span class="entry-status">{{ existenceLabel(entry) }}</span>
        </td>
        <td class="entry-actions">
          <button
            type="button"
            :aria-label="`复制第 ${index + 1} 条路径`"
            :title="`复制第 ${index + 1} 条路径`"
            data-testid="copy-path-entry"
            @click="emit('copy', entry.raw)"
          >
            ⧉
          </button>
          <button
            type="button"
            :aria-label="`打开第 ${index + 1} 个目录`"
            :title="`打开第 ${index + 1} 个目录`"
            :disabled="entry.exists === false"
            data-testid="open-env-path"
            @click="emit('open', entry.expanded)"
          >
            ↗
          </button>
        </td>
      </tr>
    </tbody>
  </table>
</template>

<style scoped>
.path-summary {
  display: flex;
  inline-size: 100%;
  min-inline-size: 0;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-2);
  overflow: hidden;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--text);
  font: inherit;
  text-align: start;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.summary-action {
  flex: 0 0 auto;
  color: var(--text);
}

.path-table {
  inline-size: 100%;
  border-collapse: collapse;
  table-layout: fixed;
}

.path-table th,
.path-table td {
  block-size: var(--row-h);
  padding-inline: var(--sp-2);
  border-block-end: var(--bw) solid var(--border);
  text-align: start;
  vertical-align: middle;
}

.path-table th {
  block-size: var(--row-h-lg);
  color: var(--text-dim);
  font-size: var(--fs-xs);
  font-weight: 500;
}

.path-table th:first-child,
.path-table td:first-child {
  inline-size: 3rem;
}

.path-table th:nth-child(3),
.path-table td:nth-child(3) {
  inline-size: 8rem;
}

.path-table th:last-child,
.path-table td:last-child {
  inline-size: 6rem;
}

.entry-index,
.entry-path code {
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
}

.empty-path {
  color: var(--text-dim);
  font-size: var(--fs-sm);
}

.entry-path code {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.entry-status {
  margin-inline-end: var(--sp-1);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.entry-actions {
  white-space: nowrap;
}

.entry-actions button {
  inline-size: var(--control-h);
  block-size: var(--control-h);
  border: 0;
  border-radius: var(--r-sm);
  background: transparent;
  color: var(--text);
}

.entry-actions button:hover:not(:disabled) {
  background: var(--surface-2);
}

.entry-actions button:disabled {
  opacity: 0.4;
}
</style>
