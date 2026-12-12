<script setup lang="ts">
import type { PortRow, RiskLevel } from '../../api/ports'

const props = defineProps<{ rows: PortRow[]; selected?: PortRow | null }>()

const emit = defineEmits<{
  select: [row: PortRow]
}>()

const DOT_STATE: Record<RiskLevel, string> = {
  safe: 'pass',
  caution: 'warn',
  blocked: 'fail',
}

function displayAddress(row: PortRow): string {
  if (row.family === 'ipv6' && !row.address.startsWith('[')) {
    return '[' + row.address + ']'
  }
  return row.address
}

function displayOrDash(value: string): string {
  return value.trim() === '' ? '—' : value
}

function processLabel(row: PortRow): string {
  if (!row.is_wsl_relay) {
    return displayOrDash(row.process_name)
  }
  if (row.wsl === null) {
    return 'WSL · 未识别'
  }
  return 'WSL: ' + row.wsl.distro + ' · ' + (row.wsl.name.trim() === '' ? '未识别' : row.wsl.name)
}

function dotState(row: PortRow): string {
  return DOT_STATE[row.risk_level] ?? 'warn'
}

function statusTitle(row: PortRow): string {
  return row.risk_reason !== '' ? row.risk_reason : '进程信息可读'
}

function isSelected(row: PortRow): boolean {
  return props.selected != null && props.selected === row
}

function sourceLabel(row: PortRow): string {
  return row.source === 'wsl'
    ? 'WSL: ' + (row.distro || '未知发行版')
    : 'Windows'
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
          :data-selected="isSelected(row) ? 'true' : 'false'"
          :class="{ selected: isSelected(row) }"
          tabindex="0"
          @click="emit('select', row)"
          @keydown.enter="emit('select', row)"
          @keydown.space.prevent="emit('select', row)"
        >
          <td class="mono">{{ row.port }}</td>
          <td>{{ row.protocol.toUpperCase() }}</td>
          <td class="mono">{{ displayAddress(row) }}</td>
          <td class="mono">{{ row.pid ?? '—' }}</td>
          <td class="process">
            <div class="process-cell">
              <span
                class="status-dot"
                role="img"
                data-testid="port-status-dot"
                :data-state="dotState(row)"
                :title="statusTitle(row)"
                :aria-label="statusTitle(row)"
              />
              <span class="process-name" :title="processLabel(row)">{{ processLabel(row) }}</span>
              <span class="source-badge" data-testid="port-source-badge">
                {{ sourceLabel(row) }}
              </span>
              <span
                v-if="row.restricted"
                class="restricted-badge"
                data-testid="restricted-badge"
              >
                受限
              </span>
            </div>
          </td>
          <td class="cmdline" data-testid="port-cmdline" :title="row.cmdline">
            {{ displayOrDash(row.cmdline) }}
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.table-wrap {
  flex: 1;
  min-block-size: 0;
  min-inline-size: 0;
  overflow: auto;
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface);
}

.ports-table {
  inline-size: 100%;
  min-inline-size: 60rem;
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
  cursor: pointer;
}

.ports-table tbody tr:hover {
  background: var(--surface-2);
}

.ports-table tbody tr.selected {
  background: var(--accent-bg);
  box-shadow: inset calc(var(--bw) * 2) 0 0 var(--accent);
}

.ports-table tbody tr.selected:hover {
  background: var(--accent-bg);
}

.source-badge {
  flex: 0 0 auto;
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  padding: 0 var(--sp-1);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.ports-table th:nth-child(1),
.ports-table td:nth-child(1) {
  inline-size: 5rem;
}

.ports-table th:nth-child(2),
.ports-table td:nth-child(2) {
  inline-size: 5rem;
}

.ports-table th:nth-child(3),
.ports-table td:nth-child(3) {
  inline-size: 12rem;
}

.ports-table th:nth-child(4),
.ports-table td:nth-child(4) {
  inline-size: 5rem;
}

.ports-table th:nth-child(5),
.ports-table td:nth-child(5) {
  inline-size: 14rem;
}

.mono {
  font-family: var(--font-mono);
}

.process-cell {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  min-inline-size: 0;
}

.process-name {
  min-inline-size: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.restricted-badge {
  flex: none;
  padding: 0 var(--sp-2);
  border: var(--bw) solid var(--warn);
  border-radius: var(--r-pill);
  color: var(--warn);
  font-size: var(--fs-xs);
  line-height: var(--sp-4);
}
</style>
