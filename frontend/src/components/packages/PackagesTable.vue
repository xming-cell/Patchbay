<script setup lang="ts">
import type { PackageRow } from '../../api/packages'

defineProps<{ rows: PackageRow[]; copiedKey: string | null }>()

const emit = defineEmits<{
  copy: [value: string, key: string]
}>()

function rowKey(row: PackageRow): string {
  return (
    (row.source || 'windows') +
    ':' +
    (row.distro || '') +
    ':' +
    row.manager +
    ':' +
    row.name +
    ':' +
    row.install_location
  )
}

function sourceLabel(row: PackageRow): string {
  return row.source === 'wsl'
    ? 'WSL: ' + (row.distro || '未知发行版')
    : 'Windows'
}
</script>

<template>
  <div class="table-wrap">
    <table class="packages-table">
      <thead>
        <tr>
          <th>名称</th>
          <th>版本</th>
          <th>管理器</th>
          <th>安装位置</th>
          <th><span class="sr-only">复制</span></th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="row in rows"
          :key="rowKey(row)"
          data-testid="package-row"
        >
          <td class="mono" :title="row.name">
            <span>{{ row.name }}</span>
            <span class="source-badge" data-testid="package-source-badge">
              {{ sourceLabel(row) }}
            </span>
          </td>
          <td :title="row.version">{{ row.version }}</td>
          <td>{{ row.manager }}</td>
          <td class="mono location" :title="row.install_location">{{ row.install_location }}</td>
          <td class="actions">
            <button
              type="button"
              :aria-label="'复制包名 ' + row.name"
              :title="'复制包名 ' + row.name"
              data-testid="copy-package-name"
              @click="emit('copy', row.name, rowKey(row) + ':name')"
            >
              {{ copiedKey === rowKey(row) + ':name' ? '已复制' : '复制名称' }}
            </button>
            <button
              type="button"
              :aria-label="'复制安装位置 ' + row.name"
              :title="'复制安装位置 ' + row.name"
              data-testid="copy-package-location"
              @click="emit('copy', row.install_location, rowKey(row) + ':location')"
            >
              {{ copiedKey === rowKey(row) + ':location' ? '已复制' : '复制位置' }}
            </button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.table-wrap {
  min-inline-size: 0;
  overflow: auto;
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface);
}

.packages-table {
  inline-size: 100%;
  min-inline-size: 48rem;
  border-collapse: collapse;
  table-layout: fixed;
  font-size: var(--fs-sm);
}

.packages-table th,
.packages-table td {
  overflow: hidden;
  padding: 0 var(--sp-3);
  border-block-end: var(--bw) solid var(--border);
  text-align: start;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.packages-table th {
  position: sticky;
  inset-block-start: 0;
  z-index: 1;
  block-size: calc(var(--sp-5) + var(--sp-3));
  background: var(--surface-2);
  color: var(--text-dim);
  font-weight: 500;
}

.packages-table tbody tr {
  block-size: calc(var(--sp-5) + var(--sp-3));
}

.packages-table th:nth-child(1),
.packages-table td:nth-child(1) {
  inline-size: 20%;
}

.packages-table th:nth-child(2),
.packages-table td:nth-child(2) {
  inline-size: 12%;
}

.packages-table th:nth-child(3),
.packages-table td:nth-child(3) {
  inline-size: 12%;
}

.packages-table th:nth-child(5),
.packages-table td:nth-child(5) {
  inline-size: 13rem;
}

.mono {
  font-family: var(--font-mono);
}

.source-badge {
  display: inline-block;
  margin-inline-start: var(--sp-1);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  padding: 0 var(--sp-1);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.location {
  max-inline-size: 0;
}

.actions {
  display: flex;
  align-items: center;
  gap: var(--sp-1);
}

.actions button {
  min-block-size: var(--control-h);
  padding-inline: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  background: var(--surface-2);
  color: var(--text);
  font-size: var(--fs-xs);
}

.actions button:hover {
  border-color: var(--accent-border);
  color: var(--text-h);
}

.sr-only {
  position: absolute;
  inline-size: var(--bw);
  block-size: var(--bw);
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
}
</style>
