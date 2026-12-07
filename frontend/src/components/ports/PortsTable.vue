<script setup lang="ts">
import type { PortRow } from '../../api/ports'

defineProps<{ rows: PortRow[] }>()

function displayAddress(row: PortRow): string {
  if (row.family === 'ipv6' && !row.address.startsWith('[')) {
    return '[' + row.address + ']'
  }
  return row.address
}

function displayOrDash(value: string): string {
  return value.trim() === '' ? '—' : value
}
</script>

<template>
  <div class="table-wrap">
    <table class="ports-table" data-testid="ports-table">
      <thead>
        <tr>
          <th>端口</th>
          <th>协议</th>
          <th>地址</th>
          <th>PID</th>
          <th>进程</th>
          <th>命令行</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="row in rows"
          :key="row.port + '-' + row.protocol + '-' + row.address + '-' + (row.pid ?? 'none')"
          data-testid="port-row"
        >
          <td class="mono">{{ row.port }}</td>
          <td>{{ row.protocol.toUpperCase() }}</td>
          <td class="mono">{{ displayAddress(row) }}</td>
          <td class="mono">{{ row.pid ?? '—' }}</td>
          <td class="process">
            <span
              v-if="row.restricted"
              class="restricted"
              data-testid="restricted-badge"
              title="进程信息不可读"
              >受限</span
            >
            <span :title="row.process_name">{{ displayOrDash(row.process_name) }}</span>
          </td>
          <td class="cmdline" :title="row.cmdline">{{ displayOrDash(row.cmdline) }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.table-wrap {
  flex: 1;
  min-block-size: 0;
  overflow: auto;
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface);
}

.ports-table {
  inline-size: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  font-size: var(--fs-sm);
}

.ports-table th,
.ports-table td {
  padding: 0 var(--sp-3);
  border-block-end: var(--bw) solid var(--border);
  text-align: start;
  vertical-align: middle;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ports-table th {
  position: sticky;
  inset-block-start: 0;
  z-index: 1;
  block-size: calc(var(--sp-5) + var(--sp-3));
  background: var(--surface-2);
  color: var(--text-dim);
  font-weight: 500;
}

.ports-table tbody tr {
  block-size: calc(var(--sp-5) + var(--sp-3));
}

.ports-table tbody tr:hover {
  background: var(--surface-2);
}

.ports-table th:nth-child(1),
.ports-table td:nth-child(1) {
  inline-size: 8%;
}

.ports-table th:nth-child(2),
.ports-table td:nth-child(2) {
  inline-size: 8%;
}

.ports-table th:nth-child(3),
.ports-table td:nth-child(3) {
  inline-size: 18%;
}

.ports-table th:nth-child(4),
.ports-table td:nth-child(4) {
  inline-size: 8%;
}

.ports-table th:nth-child(5),
.ports-table td:nth-child(5) {
  inline-size: 18%;
}

.ports-table th:nth-child(6),
.ports-table td:nth-child(6) {
  inline-size: 40%;
}

.mono {
  font-family: var(--font-mono);
}

.process {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
}

.restricted {
  flex: none;
  padding: 0 var(--sp-2);
  border: var(--bw) solid var(--warn);
  border-radius: var(--r-pill);
  color: var(--warn);
  font-size: var(--fs-xs);
  line-height: var(--sp-5);
}
</style>
