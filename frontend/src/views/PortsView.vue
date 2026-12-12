<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import { ApiError } from '../api/client'
import {
  fetchPorts,
  killPortProcess,
  killWslProcess,
  type PortProtocol,
  type PortRow,
  type PortsSnapshot,
} from '../api/ports'
import { requestShutdown } from '../api/app'
import KillConfirmDialog from '../components/ports/KillConfirmDialog.vue'
import PortDrawer from '../components/ports/PortDrawer.vue'
import PortsTable from '../components/ports/PortsTable.vue'
import QuitDialog from '../components/shell/QuitDialog.vue'
import PageHeader from '../components/ui/PageHeader.vue'
import PageState from '../components/ui/PageState.vue'

type ProtocolFilter = 'all' | PortProtocol

const snapshot = ref<PortsSnapshot | null>(null)
const loading = ref(false)
const error = ref('')
const search = ref('')
const protocolFilter = ref<ProtocolFilter>('all')
const lastRefreshed = ref('')
const selected = ref<PortRow | null>(null)
const confirmOpen = ref(false)
const killing = ref(false)
const notice = ref('')
const killError = ref('')
const quitOpen = ref(false)
const quitPort = ref<number | null>(null)
const quitting = ref(false)
const quitError = ref('')

const protocolOptions: ReadonlyArray<{ value: ProtocolFilter; label: string }> = [
  { value: 'all', label: '全部' },
  { value: 'tcp', label: 'TCP' },
  { value: 'udp', label: 'UDP' },
]

const rows = computed(() => snapshot.value?.rows ?? [])

const filteredRows = computed(() => {
  const needle = search.value.trim().toLowerCase()
  return rows.value.filter((row) => {
    if (protocolFilter.value !== 'all' && row.protocol !== protocolFilter.value) {
      return false
    }
    if (needle === '') {
      return true
    }
    const haystack = [
      String(row.port),
      row.pid === null ? '' : String(row.pid),
      row.process_name,
      row.cmdline,
    ]
      .join(' ')
      .toLowerCase()
    return haystack.includes(needle)
  })
})

const initialLoading = computed(() => loading.value && snapshot.value === null)
const isEmpty = computed(
  () => snapshot.value !== null && rows.value.length === 0 && !loading.value && error.value === '',
)
const noMatch = computed(
  () => rows.value.length > 0 && filteredRows.value.length === 0,
)

function messageOf(cause: unknown): string {
  if (cause instanceof ApiError) {
    return cause.message
  }
  return cause instanceof Error ? cause.message : '请求失败'
}

function formatTime(iso: string): string {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) {
    return ''
  }
  return date.toLocaleTimeString('zh-CN', { hour12: false })
}

async function load(refresh = false): Promise<void> {
  if (loading.value) {
    return
  }
  loading.value = true
  error.value = ''
  try {
    const next = await fetchPorts(refresh)
    snapshot.value = next
    lastRefreshed.value = formatTime(next.generated_at)
  } catch (cause) {
    error.value = messageOf(cause)
  } finally {
    loading.value = false
  }
}

function clearFilters(): void {
  search.value = ''
  protocolFilter.value = 'all'
}

function sameRow(a: PortRow, b: PortRow): boolean {
  return a.port === b.port && a.protocol === b.protocol && a.address === b.address && a.pid === b.pid
}

function selectRow(row: PortRow): void {
  selected.value = row
  notice.value = ''
  killError.value = ''
}

function closeDetail(): void {
  selected.value = null
  confirmOpen.value = false
}

function requestKill(): void {
  const row = selected.value
  if (row === null) {
    return
  }
  if (row.is_self) {
    quitPort.value = row.port
    quitError.value = ''
    quitOpen.value = true
    return
  }
  if (row.is_wsl_relay && row.wsl === null) {
    return
  }
  if (row.risk_level === 'blocked') {
    return
  }
  killError.value = ''
  confirmOpen.value = true
}

function closeQuit(): void {
  if (quitting.value) {
    return
  }
  quitOpen.value = false
}

async function confirmQuit(): Promise<void> {
  if (quitting.value) {
    return
  }
  quitting.value = true
  quitError.value = ''
  try {
    await requestShutdown()
  } catch (cause) {
    quitError.value = messageOf(cause)
  } finally {
    quitting.value = false
  }
}

async function confirmKill(): Promise<void> {
  const row = selected.value
  if (row === null || killing.value) {
    return
  }
  if (row.is_wsl_relay) {
    const app = row.wsl
    if (app === null) {
      return
    }
    killing.value = true
    killError.value = ''
    try {
      const result = await killWslProcess(app.distro, app.pid, row.port)
      confirmOpen.value = false
      selected.value = null
      notice.value = `已在 WSL（${result.distro}）内结束 PID ${result.pid}，端口 ${row.port} 已释放`
      await load()
    } catch (cause) {
      confirmOpen.value = false
      killError.value = messageOf(cause)
    } finally {
      killing.value = false
    }
    return
  }
  if (row.pid === null) {
    return
  }
  killing.value = true
  killError.value = ''
  try {
    const result = await killPortProcess(row.pid, row.create_time)
    confirmOpen.value = false
    selected.value = null
    notice.value = result.killed
      ? `已结束 PID ${result.pid}，端口 ${row.port} 已释放`
      : `PID ${result.pid} 已不存在，端口 ${row.port} 已释放`
    await load()
  } catch (cause) {
    confirmOpen.value = false
    killError.value = messageOf(cause)
  } finally {
    killing.value = false
  }
}

watch(filteredRows, (next) => {
  if (selected.value === null) {
    return
  }
  const current: PortRow = selected.value
  const match = next.find((row) => sameRow(row, current))
  if (match === undefined) {
    closeDetail()
    return
  }
  selected.value = match
})

onMounted(() => {
  void load()
})
</script>

<template>
  <main class="ports">
    <PageHeader
      title="端口"
      badge="可释放"
      lead="本机正在监听的 TCP 与 UDP 端口；点开一行查看进程详情，必要时结束进程以释放端口。"
    >
      <template #actions>
        <span v-if="lastRefreshed" class="refreshed" data-testid="ports-refreshed-at">
          上次刷新 {{ lastRefreshed }}
        </span>
        <button
          type="button"
          data-testid="refresh-ports"
          :disabled="loading"
          @click="load(true)"
        >
          {{ loading ? '刷新中…' : '刷新' }}
        </button>
      </template>
    </PageHeader>

    <p
      v-for="warning in snapshot?.warnings ?? []"
      :key="warning"
      class="source-warning"
      role="status"
      data-testid="ports-source-warning"
    >
      {{ warning }}
    </p>

    <PageState
      v-if="error"
      state="error"
      :message="error"
      test-id="ports-error"
    >
      <template #action>
        <button type="button" data-testid="retry-ports" :disabled="loading" @click="load(false)">
          重试
        </button>
      </template>
    </PageState>

    <p v-if="notice" class="notice" role="status" data-testid="kill-notice">{{ notice }}</p>

    <p v-if="killError" class="kill-error" role="alert" data-testid="kill-error">{{ killError }}</p>

    <PageState
      v-if="initialLoading"
      state="loading"
      :loading-rows="6"
      test-id="ports-skeleton"
    />

    <template v-else>
      <section v-if="snapshot !== null" class="toolbar" aria-label="端口筛选">
        <input
          v-model="search"
          data-testid="ports-search"
          type="search"
          placeholder="搜索端口 / PID / 进程 / 命令行"
          autocomplete="off"
        />
        <div class="segmented" role="group" aria-label="协议筛选">
          <button
            v-for="option in protocolOptions"
            :key="option.value"
            type="button"
            :data-testid="'protocol-' + option.value"
            :aria-pressed="protocolFilter === option.value"
            :class="{ active: protocolFilter === option.value }"
            @click="protocolFilter = option.value"
          >
            {{ option.label }}
          </button>
        </div>
      </section>

      <PageState
        v-if="isEmpty"
        state="empty"
        message="没有发现监听端口"
        test-id="ports-empty"
      >
        <template #action>
          <button type="button" data-testid="empty-refresh" :disabled="loading" @click="load(false)">
            刷新
          </button>
        </template>
      </PageState>

      <PageState
        v-else-if="noMatch"
        state="no-match"
        message="没有匹配的端口"
        test-id="ports-no-match"
      >
        <template #action>
          <button type="button" data-testid="clear-filters" @click="clearFilters">清空搜索</button>
        </template>
      </PageState>

      <PortsTable
        v-else-if="filteredRows.length > 0"
        :rows="filteredRows"
        :selected="selected"
        @select="selectRow"
      />
    </template>

    <PortDrawer
      :open="selected !== null"
      :row="selected"
      :busy="killing"
      @close="closeDetail"
      @kill="requestKill"
    />

    <KillConfirmDialog
      :open="confirmOpen"
      :row="selected"
      :busy="killing"
      @cancel="confirmOpen = false"
      @confirm="confirmKill"
    />

    <QuitDialog
      :open="quitOpen"
      :busy="quitting"
      :port="quitPort"
      @cancel="closeQuit"
      @confirm="confirmQuit"
    />

    <p v-if="quitError" class="kill-error" role="alert" data-testid="quit-error">{{ quitError }}</p>
  </main>
</template>

<style scoped>
.ports {
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
  inline-size: 100%;
  min-inline-size: 0;
  block-size: 100%;
  margin: 0;
  padding: var(--sp-5);
  text-align: start;
  overflow: hidden;
}

.page-head {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-3);
  align-items: flex-end;
  justify-content: space-between;
}

.title-row {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
}

.title-row h1 {
  margin: 0;
  font-size: var(--fs-xl);
  letter-spacing: 0;
}

.readonly-badge {
  padding: 0 var(--sp-2);
  border: var(--bw) solid var(--border-strong);
  border-radius: var(--r-pill);
  color: var(--text-dim);
  font-size: var(--fs-xs);
  line-height: var(--sp-5);
}

.lead {
  margin: var(--sp-1) 0 0;
  color: var(--text-dim);
  font-size: var(--fs-sm);
}

.head-actions {
  display: flex;
  gap: var(--sp-3);
  align-items: center;
}

.refreshed {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.head-actions button,
.empty button,
.error button {
  padding: 0 var(--sp-3);
  block-size: var(--control-h);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
  color: var(--text);
}

.head-actions button:disabled,
.empty button:disabled,
.error button:disabled {
  opacity: 0.5;
}

.head-actions button:hover:not(:disabled),
.empty button:hover:not(:disabled),
.error button:hover:not(:disabled) {
  border-color: var(--accent-border);
  color: var(--text-h);
}

.error {
  display: flex;
  gap: var(--sp-3);
  align-items: center;
  justify-content: space-between;
  margin: 0;
  padding: var(--sp-2) var(--sp-3);
  border-inline-start: calc(var(--bw) * 3) solid var(--danger);
  background: var(--surface-2);
  color: var(--text);
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-3);
  align-items: center;
  justify-content: space-between;
}

.toolbar input {
  flex: 1 1 18rem;
  max-inline-size: 28rem;
  padding: 0 var(--sp-2);
  block-size: var(--control-h);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  color: var(--text-h);
}

.segmented {
  display: flex;
  gap: var(--sp-1);
}

.segmented button {
  padding: 0 var(--sp-3);
  block-size: var(--control-h);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-pill);
  background: transparent;
  color: var(--text-dim);
}

.segmented button.active {
  border-color: var(--accent-border);
  background: var(--accent-bg);
  color: var(--text-h);
}

.skeleton {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--sp-2);
  min-block-size: 0;
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface);
}

.skeleton-row {
  block-size: calc(var(--sp-5) + var(--sp-3));
  border-radius: var(--r-md);
  background: var(--surface-2);
  animation: pulse 1.2s ease-in-out infinite;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 0.55;
  }
  50% {
    opacity: 1;
  }
}

.empty {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
  align-items: flex-start;
  padding: var(--sp-5);
  border: var(--bw) dashed var(--border-strong);
  border-radius: var(--r-lg);
  color: var(--text-dim);
}

.empty p {
  margin: 0;
  color: var(--text);
}

.notice {
  margin: 0;
  padding: var(--sp-2) var(--sp-3);
  border-inline-start: calc(var(--bw) * 3) solid var(--ok);
  background: var(--surface-2);
  color: var(--text);
}

.kill-error {
  margin: 0;
  padding: var(--sp-2) var(--sp-3);
  border-inline-start: calc(var(--bw) * 3) solid var(--danger);
  background: var(--surface-2);
  color: var(--text);
}
</style>
