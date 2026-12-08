<script setup lang="ts">
import type { PortRow, RiskLevel } from '../../api/ports'
import Dialog from '../ui/Dialog.vue'

const props = defineProps<{ open: boolean; row: PortRow | null; busy?: boolean }>()

const emit = defineEmits<{
  close: []
  kill: []
}>()

const RISK_LABEL: Record<RiskLevel, string> = {
  safe: '可结束',
  caution: '需确认',
  blocked: '禁止结束',
}

function display(value: string): string {
  return value.trim() === '' ? '—' : value
}

function displayPid(pid: number | null): string {
  return pid === null ? '—' : String(pid)
}

function displayColumns(row: PortRow): string {
  if (row.protocol === 'udp' || row.connections === null) {
    return '—'
  }
  return String(row.connections)
}

function displayStarted(seconds: number): string {
  if (!(seconds > 0)) {
    return '—'
  }
  const date = new Date(seconds * 1000)
  if (Number.isNaN(date.getTime())) {
    return '—'
  }
  return date.toLocaleString('zh-CN', { hour12: false })
}

function riskLabel(row: PortRow): string {
  return RISK_LABEL[row.risk_level] ?? '需确认'
}

function actionLabel(row: PortRow | null): string {
  if (row === null) {
    return '结束进程'
  }
  if (row.is_self) {
    return '退出并释放'
  }
  if (row.is_wsl_relay) {
    return '在 WSL 内结束'
  }
  return '结束进程'
}

function canKill(row: PortRow | null): boolean {
  if (row === null || props.busy) {
    return false
  }
  if (row.is_self) {
    return true
  }
  if (row.is_wsl_relay && row.wsl === null) {
    return false
  }
  return row.risk_level !== 'blocked'
}

function wslUnknown(row: PortRow | null): boolean {
  return row !== null && row.is_wsl_relay && row.wsl === null
}
</script>

<template>
  <Dialog
    :open="open"
    :title="row === null ? '端口详情' : '端口 ' + row.port + ' 详情'"
    variant="drawer"
    size="port"
    @close="emit('close')"
  >
    <div v-if="row" class="detail" data-testid="port-drawer">
      <p class="risk" :data-risk="row.risk_level" data-testid="port-risk">
        <span class="risk-label">{{ riskLabel(row) }}</span>
        <span class="risk-reason">{{ row.risk_reason }}</span>
      </p>

      <dl class="facts">
        <div class="fact">
          <dt>端口</dt>
          <dd class="mono">{{ row.port }} / {{ row.protocol.toUpperCase() }} / {{ row.family }}</dd>
        </div>
        <div class="fact">
          <dt>监听地址</dt>
          <dd class="mono">{{ display(row.address) }}</dd>
        </div>
        <div class="fact">
          <dt>PID</dt>
          <dd class="mono">{{ displayPid(row.pid) }}</dd>
        </div>
        <div class="fact">
          <dt>进程名</dt>
          <dd>{{ display(row.process_name) }}</dd>
        </div>
        <div class="fact">
          <dt>可执行路径</dt>
          <dd class="mono wrap" data-testid="port-drawer-exe">{{ display(row.exe) }}</dd>
        </div>
        <div class="fact">
          <dt>所属用户</dt>
          <dd>{{ display(row.username) }}</dd>
        </div>
        <div class="fact">
          <dt>父进程</dt>
          <dd data-testid="port-drawer-parent">
            {{ row.ppid === null ? '—' : displayPid(row.ppid) + (row.parent_name === '' ? '' : ' · ' + row.parent_name) }}
          </dd>
        </div>
        <div class="fact">
          <dt>启动时间</dt>
          <dd data-testid="port-drawer-started">{{ displayStarted(row.create_time) }}</dd>
        </div>
        <div class="fact">
          <dt>连接数</dt>
          <dd data-testid="port-drawer-connections">{{ displayColumns(row) }}</dd>
        </div>
        <div class="fact">
          <dt>Patchbay 进程</dt>
          <dd>{{ row.is_patchbay ? '是' : '否' }}</dd>
        </div>
      </dl>

      <div v-if="row.wsl" class="wsl-block" data-testid="port-drawer-wsl">
        <h2>WSL</h2>
        <dl class="facts">
          <div class="fact">
            <dt>发行版</dt>
            <dd data-testid="port-drawer-wsl-distro">{{ row.wsl.distro }}</dd>
          </div>
          <div class="fact">
            <dt>内层 PID</dt>
            <dd class="mono" data-testid="port-drawer-wsl-pid">{{ row.wsl.pid }}</dd>
          </div>
          <div class="fact">
            <dt>进程名</dt>
            <dd>{{ display(row.wsl.name) }}</dd>
          </div>
          <div class="fact">
            <dt>所属用户</dt>
            <dd data-testid="port-drawer-wsl-user">{{ display(row.wsl.username) }}</dd>
          </div>
          <div class="fact">
            <dt>可执行路径</dt>
            <dd class="mono wrap" data-testid="port-drawer-wsl-exe">{{ display(row.wsl.exe) }}</dd>
          </div>
        </dl>
        <p class="cmdline mono" data-testid="port-drawer-wsl-cmdline">
          {{ display(row.wsl.cmdline) }}
        </p>
      </div>

      <div class="cmdline-block">
        <h2>命令行</h2>
        <p class="cmdline mono" data-testid="port-drawer-cmdline">{{ display(row.cmdline) }}</p>
      </div>
    </div>

    <template #footer>
      <button
        type="button"
        class="kill"
        data-testid="kill-process"
        :disabled="!canKill(row)"
        @click="emit('kill')"
      >
        {{ busy ? '结束中…' : actionLabel(row) }}
      </button>
      <p v-if="wslUnknown(row)" class="blocked-note" data-testid="wsl-unknown-note">
        WSL 内应用未识别，请在 WSL 内手动结束
      </p>
      <p
        v-else-if="row && row.risk_level === 'blocked' && !row.is_self"
        class="blocked-note"
        data-testid="kill-blocked-note"
      >
        {{ row.risk_reason }}
      </p>
    </template>
  </Dialog>
</template>

<style scoped>
.detail {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
}

.risk {
  display: flex;
  gap: var(--sp-2);
  align-items: baseline;
  margin: 0;
  padding: var(--sp-2) var(--sp-3);
  border-inline-start: calc(var(--bw) * 3) solid var(--warn);
  background: var(--surface-2);
}

.risk[data-risk='safe'] {
  border-inline-start-color: var(--ok);
}

.risk[data-risk='blocked'] {
  border-inline-start-color: var(--danger);
}

.risk-label {
  font-weight: 600;
}

.risk-reason {
  color: var(--text-dim);
}

.facts {
  display: grid;
  gap: var(--sp-2);
  margin: 0;
}

.fact {
  display: grid;
  grid-template-columns: 6rem minmax(0, 1fr);
  gap: var(--sp-2);
  align-items: baseline;
}

.fact dt {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.fact dd {
  margin: 0;
  min-inline-size: 0;
  overflow-wrap: anywhere;
}

.wsl-block,
.cmdline-block {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}

.wsl-block h2 {
  margin: 0;
  color: var(--text-dim);
  font-size: var(--fs-xs);
  font-weight: 500;
}

.wsl-block .cmdline {
  margin: 0;
  padding: var(--sp-2) var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  font-size: var(--fs-xs);
}

.cmdline-block h2 {
  margin: 0;
  color: var(--text-dim);
  font-size: var(--fs-xs);
  font-weight: 500;
}

.cmdline {
  margin: 0;
  padding: var(--sp-2) var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  font-size: var(--fs-xs);
}

.mono {
  font-family: var(--font-mono);
}

.kill {
  padding: 0 var(--sp-3);
  block-size: var(--control-h);
  border: var(--bw) solid var(--danger);
  border-radius: var(--r-md);
  background: transparent;
  color: var(--danger);
}

.kill:hover:not(:disabled) {
  background: var(--danger);
  color: var(--bg);
}

.kill:disabled {
  opacity: 0.45;
}

.blocked-note {
  margin: 0;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}
</style>
