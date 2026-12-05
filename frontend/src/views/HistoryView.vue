<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, History as HistoryIcon, RefreshCw } from 'lucide-vue-next'
import Button from '../components/ui/Button.vue'
import HistoryList from '../components/history/HistoryList.vue'
import HistoryReplay from '../components/history/HistoryReplay.vue'
import { useHistoryStore } from '../stores/history'
import { useWorkspacesStore } from '../stores/workspaces'

const history = useHistoryStore()
const workspaces = useWorkspacesStore()
const router = useRouter()

const hasSelection = computed(() => history.selected !== null)
const emptyText = computed(() =>
  history.archived
    ? '归档里还没有对话。归档只会把对话移出列表，不会删除。'
    : '还没有历史对话。去 /ai 发送第一条消息后再回来。',
)

onMounted(() => {
  void history.load()
})

function backToAi(): void {
  void router.push('/ai')
}

function onFilter(value: boolean): void {
  void history.setArchived(value)
}

function onSelect(id: string): void {
  void history.select(id)
}

function onArchive(id: string): void {
  void history.archive(id)
}

function onUnarchive(id: string): void {
  void history.unarchive(id)
}

async function onResume(id: string): Promise<void> {
  if (history.selected?.id !== id) {
    const loaded = await history.select(id)
    if (!loaded) {
      return
    }
  }
  const resumed = await history.resume()
  if (!resumed) {
    return
  }
  if (history.selected !== null) {
    workspaces.choose(history.selected.cwd)
  }
  await router.push('/ai')
}
</script>

<template>
  <main class="history-page">
    <header class="page-head">
      <div class="head-title">
        <span class="head-mark" aria-hidden="true">
          <HistoryIcon :size="20" />
        </span>
        <div>
          <h1>历史</h1>
          <p class="lead">只看本软件 history.db，不读全局会话。</p>
        </div>
      </div>
      <Button variant="ghost" @click="backToAi">
        <ArrowLeft :size="15" />
        <span>返回 AI</span>
      </Button>
    </header>

    <div class="history-tabs" role="tablist" aria-label="历史筛选">
      <button
        type="button"
        role="tab"
        :aria-selected="!history.archived"
        :class="{ active: !history.archived }"
        @click="onFilter(false)"
      >
        未归档
      </button>
      <button
        type="button"
        role="tab"
        :aria-selected="history.archived"
        :class="{ active: history.archived }"
        @click="onFilter(true)"
      >
        已归档
      </button>
      <Button
        size="icon"
        variant="ghost"
        title="刷新历史"
        aria-label="刷新历史"
        :disabled="history.loading"
        @click="history.load"
      >
        <RefreshCw :size="15" />
      </Button>
    </div>

    <p v-if="history.error" class="history-error" role="alert">
      <span>{{ history.error }}</span>
      <Button variant="ghost" @click="history.load">重试</Button>
    </p>

    <div class="history-body" :class="{ 'has-selection': hasSelection }">
      <aside class="list-pane" aria-label="历史列表">
        <p v-if="history.loading && history.items.length === 0" class="list-empty">
          加载历史…
        </p>
        <div v-else-if="history.items.length === 0" class="list-empty">
          <p>{{ emptyText }}</p>
          <Button variant="ghost" @click="backToAi">返回 AI</Button>
        </div>
        <HistoryList
          v-else
          :items="history.items"
          :loading="history.loading"
          :selected-id="history.selected?.id ?? null"
          :pending-id="history.pendingId"
          @select="onSelect"
          @archive="onArchive"
          @unarchive="onUnarchive"
          @resume="onResume"
        />
      </aside>

      <section class="replay-pane" aria-label="历史回放">
        <HistoryReplay
          :detail="history.selected"
          :loading="history.detailLoading"
          :error="history.detailError"
          :resume-error="history.resumeError"
          :resume-error-code="history.resumeErrorCode"
          :resuming="history.resuming"
          @back="history.clearSelection"
          @resume="history.selected ? onResume(history.selected.id) : undefined"
        />
      </section>
    </div>
  </main>
</template>

<style scoped>
.history-page {
  display: flex;
  flex-direction: column;
  block-size: 100%;
  min-block-size: 0;
  overflow: hidden;
}

.page-head {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-4);
  align-items: center;
  justify-content: space-between;
  padding: var(--sp-4) var(--sp-5);
  border-block-end: var(--bw) solid var(--border);
  background: var(--surface);
}

.head-title {
  display: flex;
  gap: var(--sp-3);
  align-items: center;
}

.head-mark {
  display: grid;
  place-items: center;
  inline-size: var(--sp-7);
  block-size: var(--sp-7);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
  color: var(--text-dim);
}

.page-head h1 {
  margin: 0;
  font-size: var(--fs-xl);
  line-height: 1.25;
}

.lead {
  margin: var(--sp-1) 0 0;
  color: var(--text-dim);
  font-size: var(--fs-sm);
}

.history-tabs {
  display: flex;
  gap: var(--sp-2);
  align-items: center;
  padding: var(--sp-2) var(--sp-5);
  border-block-end: var(--bw) solid var(--border);
}

.history-tabs button[role='tab'] {
  padding: var(--sp-1) var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-pill);
  background: transparent;
  color: var(--text-dim);
  font-size: var(--fs-sm);
}

.history-tabs button[role='tab'].active {
  border-color: var(--accent-border);
  background: var(--accent-bg);
  color: var(--text);
}

.history-tabs > :last-child {
  margin-inline-start: auto;
}

.history-error {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  align-items: center;
  justify-content: space-between;
  margin: 0;
  padding: var(--sp-2) var(--sp-5);
  border-block-end: var(--bw) solid var(--danger);
  background: var(--surface-2);
  color: var(--danger);
  font-size: var(--fs-sm);
}

.history-body {
  display: grid;
  grid-template-columns: var(--history-list-w) minmax(0, 1fr);
  flex: 1 1 auto;
  min-block-size: 0;
}

.list-pane {
  min-inline-size: 0;
  overflow: auto;
  border-inline-end: var(--bw) solid var(--border);
}

.list-empty {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
  align-items: flex-start;
  padding: var(--sp-5);
  color: var(--text-dim);
  font-size: var(--fs-sm);
  line-height: 1.6;
}

.list-empty p {
  margin: 0;
}

.replay-pane {
  display: flex;
  min-inline-size: 0;
  min-block-size: 0;
}

@media (max-width: 56.25rem) {
  .history-body {
    grid-template-columns: minmax(0, 1fr);
  }

  .history-body.has-selection .list-pane {
    display: none;
  }

  .history-body:not(.has-selection) .replay-pane {
    display: none;
  }

  .list-pane {
    border-inline-end: 0;
  }
}
</style>
