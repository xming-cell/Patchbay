<script setup lang="ts">
import { computed } from 'vue'
import type { PortRow } from '../../api/ports'
import Dialog from '../ui/Dialog.vue'

const props = defineProps<{ open: boolean; row: PortRow | null; busy?: boolean }>()

const emit = defineEmits<{
  cancel: []
  confirm: []
}>()

const wsl = computed(() => props.row?.wsl ?? null)
const title = computed(() => (wsl.value === null ? '结束进程？' : '在 WSL 内结束进程？'))

function display(value: string): string {
  return value.trim() === '' ? '—' : value
}

function caution(row: PortRow | null): boolean {
  return row !== null && row.risk_level === 'caution'
}
</script>

<template>
  <Dialog :open="open" :title="title" variant="center" size="center" @close="emit('cancel')">
    <div v-if="row" class="confirm" data-testid="kill-confirm">
      <p
        class="warning"
        data-testid="kill-confirm-warning"
        :data-caution="caution(row) ? 'true' : 'false'"
      >
        <template v-if="wsl">
          结束后该进程会立即退出，<strong>DSH 会话会断开</strong>。将在 WSL 发行版
          {{ wsl.distro }} 内结束 PID {{ wsl.pid }}，不会结束 Windows 侧的 relay 进程。
        </template>
        <template v-else>结束后该进程会立即退出，占用此端口的服务将中断。</template>
      </p>
      <dl class="facts">
        <div class="fact">
          <dt>进程</dt>
          <dd>{{ display(row.process_name) }}</dd>
        </div>
        <div class="fact">
          <dt>PID</dt>
          <dd class="mono">{{ row.pid === null ? '—' : row.pid }}</dd>
        </div>
        <div class="fact">
          <dt>端口</dt>
          <dd class="mono">{{ row.port }} / {{ row.protocol.toUpperCase() }}</dd>
        </div>
        <div v-if="wsl" class="fact">
          <dt>发行版</dt>
          <dd>{{ wsl.distro }}</dd>
        </div>
        <div v-if="wsl" class="fact">
          <dt>内层 PID</dt>
          <dd class="mono" data-testid="kill-confirm-wsl-pid">{{ wsl.pid }}</dd>
        </div>
        <div class="fact">
          <dt>路径</dt>
          <dd class="mono">{{ display(row.exe) }}</dd>
        </div>
        <div class="fact">
          <dt>命令行</dt>
          <dd class="mono" data-testid="kill-confirm-cmdline">{{ display(row.cmdline) }}</dd>
        </div>
        <div class="fact">
          <dt>风险</dt>
          <dd>{{ display(row.risk_reason) }}</dd>
        </div>
      </dl>
    </div>

    <template #footer>
      <button type="button" data-testid="kill-confirm-no" :disabled="busy" @click="emit('cancel')">
        取消
      </button>
      <button
        type="button"
        class="danger"
        data-testid="kill-confirm-yes"
        :disabled="busy"
        @click="emit('confirm')"
      >
        {{ busy ? '结束中…' : '确认结束' }}
      </button>
    </template>
  </Dialog>
</template>

<style scoped>
.confirm {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
}

.warning {
  margin: 0;
  color: var(--text);
}

.warning[data-caution='true'] {
  padding: var(--sp-2) var(--sp-3);
  border-inline-start: calc(var(--bw) * 3) solid var(--warn);
  background: var(--surface-2);
}

.facts {
  display: grid;
  gap: var(--sp-2);
  margin: 0;
}

.fact {
  display: grid;
  grid-template-columns: 5rem minmax(0, 1fr);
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

.mono {
  font-family: var(--font-mono);
}

button {
  padding: 0 var(--sp-3);
  block-size: var(--control-h);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
  color: var(--text);
}

button.danger {
  border-color: var(--danger);
  background: transparent;
  color: var(--danger);
}

button.danger:hover:not(:disabled) {
  background: var(--danger);
  color: var(--bg);
}

button:disabled {
  opacity: 0.45;
}

button:last-child {
  margin-inline-start: auto;
}
</style>
