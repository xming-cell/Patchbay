<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { ApiError } from '../api/client'
import {
  fetchPackages,
  type PackageEcosystem,
  type PackageEcosystemSnapshot,
  type PackageManager,
  type PackageManagerStatus,
  type PackagesSnapshot,
} from '../api/packages'
import PackagesTable from '../components/packages/PackagesTable.vue'
import PageHeader from '../components/ui/PageHeader.vue'
import PageState from '../components/ui/PageState.vue'

const ECOSYSTEMS: ReadonlyArray<{ id: PackageEcosystem; label: string }> = [
  { id: 'node', label: 'Node' },
  { id: 'python', label: 'Python' },
  { id: 'windows', label: 'Windows' },
  { id: 'rust', label: 'Rust' },
  { id: 'go', label: 'Go' },
]

const snapshot = ref<PackagesSnapshot | null>(null)
const activeEcosystem = ref<PackageEcosystem>('node')
const activeManager = ref<PackageManager | 'all'>('all')
const search = ref('')
const loading = ref(false)
const error = ref('')
const retryingManagers = ref<PackageManager[]>([])
const copiedKey = ref<string | null>(null)
const refreshedAt = ref('')

const current = computed<PackageEcosystemSnapshot | null>(
  () =>
    snapshot.value?.ecosystems.find(
      (item) => item.ecosystem === activeEcosystem.value,
    ) ?? null,
)

const visibleRows = computed(() => {
  const needle = search.value.trim().toLocaleLowerCase()
  const packages = (snapshot.value?.ecosystems ?? [])
    .filter((item) => item.ecosystem === activeEcosystem.value)
    .flatMap((item) => item.packages)
  return packages.filter((row) => {
    if (activeManager.value !== 'all' && row.manager !== activeManager.value) {
      return false
    }
    if (needle === '') {
      return true
    }
    return [row.name, row.version, row.manager, row.install_location]
      .join(' ')
      .toLocaleLowerCase()
      .includes(needle)
  })
})

function messageOf(cause: unknown): string {
  if (cause instanceof ApiError) {
    return cause.message
  }
  return cause instanceof Error ? cause.message : '请求失败'
}

function formatTime(value: string): string {
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? ''
    : date.toLocaleTimeString('zh-CN', { hour12: false })
}

function countFor(ecosystem: PackageEcosystem): number {
  return (snapshot.value?.ecosystems ?? [])
    .filter((item) => item.ecosystem === ecosystem)
    .reduce((total, item) => total + item.packages.length, 0)
}

function managerLabel(manager: PackageManager): string {
  return manager
}

function stateLabel(status: PackageManagerStatus): string {
  if (status.state === 'not_installed') {
    return '未安装'
  }
  if (status.state === 'error') {
    return '读取失败'
  }
  return '已读取'
}

function managerNames(item: PackageEcosystemSnapshot): string {
  return item.managers.map((manager) => manager.manager).join('、')
}

function emptyMessage(item: PackageEcosystemSnapshot): string {
  const hasAvailable = item.managers.some((manager) => manager.state === 'available')
  return hasAvailable
    ? '未检测到已安装的全局包。已检查：' + managerNames(item)
    : '没有可读取的已安装管理器。已检查：' + managerNames(item)
}

async function load(options: { refresh?: boolean; retryManager?: PackageManager } = {}): Promise<void> {
  if (loading.value && options.retryManager === undefined) {
    return
  }
  loading.value = options.retryManager === undefined
  if (options.retryManager === undefined) {
    error.value = ''
  } else {
    retryingManagers.value = [...retryingManagers.value, options.retryManager]
  }
  try {
    snapshot.value = await fetchPackages(options)
    refreshedAt.value = formatTime(snapshot.value.generated_at)
  } catch (cause) {
    error.value = messageOf(cause)
  } finally {
    loading.value = false
    if (options.retryManager !== undefined) {
      retryingManagers.value = retryingManagers.value.filter(
        (manager) => manager !== options.retryManager,
      )
    }
  }
}

async function copy(value: string, key: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(value)
    copiedKey.value = key
    window.setTimeout(() => {
      if (copiedKey.value === key) {
        copiedKey.value = null
      }
    }, 1500)
  } catch {
    error.value = '复制失败，请检查剪贴板权限后重试。'
  }
}

function selectEcosystem(ecosystem: PackageEcosystem): void {
  activeEcosystem.value = ecosystem
  activeManager.value = 'all'
}

onMounted(() => {
  void load()
})
</script>

<template>
  <main class="packages">
    <PageHeader
      title="全局包"
      badge="只读"
      lead="查看当前主机已安装的全局包与开发工具；本页不会安装、卸载或升级。"
    >
      <template #actions>
        <span v-if="refreshedAt" data-testid="packages-refreshed-at">
          上次刷新 {{ refreshedAt }}<span v-if="snapshot?.cached"> · 缓存</span>
        </span>
        <button
          type="button"
          data-testid="refresh-packages"
          :disabled="loading"
          @click="load({ refresh: true })"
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
      data-testid="packages-source-warning"
    >
      {{ warning }}
    </p>

    <PageState
      v-if="error"
      state="error"
      :message="error"
      test-id="packages-error"
    >
      <template #action>
        <button type="button" :disabled="loading" @click="load({ refresh: true })">重试全部</button>
      </template>
    </PageState>

    <PageState
      v-if="loading && snapshot === null"
      state="loading"
      :loading-rows="6"
      test-id="packages-skeleton"
    />

    <template v-else-if="snapshot !== null && current !== null">
      <nav class="ecosystem-tabs" role="tablist" aria-label="包生态">
        <button
          v-for="item in ECOSYSTEMS"
          :key="item.id"
          type="button"
          role="tab"
          :aria-selected="activeEcosystem === item.id"
          :data-testid="'ecosystem-' + item.id"
          :class="{ active: activeEcosystem === item.id }"
          @click="selectEcosystem(item.id)"
        >
          {{ item.label }} <span>{{ countFor(item.id) }}</span>
        </button>
      </nav>

      <section class="toolbar" aria-label="包筛选">
        <div class="manager-filters" role="group" aria-label="管理器筛选">
          <button
            type="button"
            :aria-pressed="activeManager === 'all'"
            :class="{ active: activeManager === 'all' }"
            @click="activeManager = 'all'"
          >
            全部
          </button>
          <button
            v-for="status in current.managers"
            :key="status.manager"
            type="button"
            :aria-pressed="activeManager === status.manager"
            :class="{ active: activeManager === status.manager }"
            @click="activeManager = status.manager"
          >
            {{ managerLabel(status.manager) }}
          </button>
        </div>
        <input
          v-model="search"
          data-testid="packages-search"
          type="search"
          placeholder="搜索名称 / 版本 / 管理器 / 位置"
          autocomplete="off"
        />
      </section>

      <section class="manager-statuses" aria-label="管理器状态">
        <div
          v-for="status in current.managers"
          :key="status.manager"
          class="manager-status"
          :data-state="status.state"
          :data-testid="'manager-status-' + status.manager"
        >
          <div class="status-copy">
            <strong>{{ status.manager }}</strong>
            <span>{{ stateLabel(status) }}</span>
            <span v-if="status.message">{{ status.message }}</span>
          </div>
          <button
            v-if="status.state === 'error'"
            type="button"
            :disabled="retryingManagers.includes(status.manager)"
            :aria-label="'重试 ' + status.manager"
            :data-testid="'retry-manager-' + status.manager"
            @click="load({ retryManager: status.manager })"
          >
            {{ retryingManagers.includes(status.manager) ? '重试中…' : '重试' }}
          </button>
        </div>
      </section>

      <PageState
        v-if="current.packages.length === 0"
        state="empty"
        :message="emptyMessage(current)"
        test-id="packages-empty"
      />
      <PageState
        v-else-if="visibleRows.length === 0"
        state="no-match"
        message="没有匹配的全局包"
        test-id="packages-no-match"
      >
        <template #action>
          <button type="button" @click="search = ''; activeManager = 'all'">清空筛选</button>
        </template>
      </PageState>
      <PackagesTable
        v-else
        :rows="visibleRows"
        :copied-key="copiedKey"
        @copy="copy"
      />
    </template>
  </main>
</template>

<style scoped>
.packages {
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
  inline-size: 100%;
  min-inline-size: 0;
  block-size: 100%;
  padding: var(--sp-5);
  overflow: hidden;
}

.page-head,
.head-actions,
.title-row,
.toolbar,
.manager-filters,
.manager-status,
.status-copy {
  display: flex;
  align-items: center;
}

.page-head,
.toolbar {
  flex-wrap: wrap;
  justify-content: space-between;
  gap: var(--sp-3);
}

.page-head {
  align-items: flex-end;
}

.title-row {
  gap: var(--sp-3);
}

h1 {
  margin: 0;
  font-size: var(--fs-xl);
}

.lead {
  margin: var(--sp-1) 0 0;
  color: var(--text-dim);
  font-size: var(--fs-sm);
}

.readonly-badge,
.ecosystem-tabs button,
.manager-filters button {
  border: var(--bw) solid var(--border);
  border-radius: var(--r-pill);
}

.readonly-badge {
  padding-inline: var(--sp-2);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.head-actions {
  gap: var(--sp-3);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.head-actions button,
.error button,
.empty button,
.manager-status button {
  min-block-size: var(--control-h);
  padding-inline: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
  color: var(--text);
}

.ecosystem-tabs,
.manager-filters {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
}

.ecosystem-tabs button,
.manager-filters button {
  min-block-size: var(--control-h);
  padding-inline: var(--sp-3);
  background: transparent;
  color: var(--text-dim);
}

.ecosystem-tabs button.active,
.manager-filters button.active {
  border-color: var(--accent-border);
  background: var(--accent-bg);
  color: var(--text-h);
}

.ecosystem-tabs span {
  margin-inline-start: var(--sp-1);
  color: var(--text-dim);
}

.toolbar input {
  flex: 1 1 18rem;
  max-inline-size: 28rem;
  min-block-size: var(--control-h);
  padding-inline: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  color: var(--text-h);
}

.manager-statuses {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
}

.manager-status {
  justify-content: space-between;
  gap: var(--sp-3);
  min-inline-size: 15rem;
  padding: var(--sp-2) var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface);
}

.manager-status[data-state='error'] {
  border-inline-start: calc(var(--bw) * 3) solid var(--danger);
}

.status-copy {
  flex-wrap: wrap;
  gap: var(--sp-2);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.status-copy strong {
  color: var(--text);
}

.manager-status button {
  min-block-size: var(--control-h);
}

.empty,
.error {
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
}

.empty p {
  margin: 0;
}

.error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-3);
  border-inline-start: calc(var(--bw) * 3) solid var(--danger);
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

.skeleton div {
  block-size: calc(var(--sp-5) + var(--sp-3));
  border-radius: var(--r-md);
  background: var(--surface-2);
}

.head-actions button:disabled,
.error button:disabled,
.manager-status button:disabled {
  opacity: 0.55;
}
</style>
