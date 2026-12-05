<script setup lang="ts">
import { Archive, ArchiveRestore, MessageSquare, RotateCcw } from 'lucide-vue-next'
import Button from '../ui/Button.vue'
import ToolLogo from '../shell/ToolLogo.vue'
import { defaultTool, toolById } from '../../modules/tools'
import type { HistoryStatus, HistorySummary } from '../../api/history'

defineProps<{
  items: HistorySummary[]
  loading: boolean
  selectedId: string | null
  pendingId: string | null
}>()

const emit = defineEmits<{
  select: [id: string]
  archive: [id: string]
  unarchive: [id: string]
  resume: [id: string]
}>()

function toolFor(id: string) {
  return toolById(id) ?? defaultTool
}

function statusLabel(status: HistoryStatus): string {
  if (status === 'active') return '进行中'
  if (status === 'interrupted') return '已中断'
  return '已结束'
}

function statusState(status: HistoryStatus): string {
  if (status === 'active') return 'active'
  if (status === 'interrupted') return 'interrupted'
  return 'closed'
}

function formatDate(value: string): string {
  return value.slice(0, 10)
}
</script>

<template>
  <ul class="history-list">
    <li
      v-for="item in items"
      :key="item.id"
      class="history-row"
      :class="{ 'is-selected': item.id === selectedId }"
    >
      <div class="row-head">
        <button
          type="button"
          class="row-select"
          :aria-current="item.id === selectedId ? 'true' : undefined"
          @click="emit('select', item.id)"
        >
          <span class="row-date">{{ formatDate(item.created_at) }}</span>
          <span class="row-title">{{ item.title }}</span>
        </button>
        <Button
          size="icon"
          variant="ghost"
          :disabled="pendingId === item.id"
          :title="item.archived ? '取消归档' : '归档'"
          :aria-label="item.archived ? '取消归档' : '归档'"
          @click="item.archived ? emit('unarchive', item.id) : emit('archive', item.id)"
        >
          <ArchiveRestore v-if="item.archived" :size="15" />
          <Archive v-else :size="15" />
        </Button>
      </div>

      <div class="row-meta">
        <span class="row-tool">
          <ToolLogo :tool="toolFor(item.tool_id)" size="sm" />
          {{ toolFor(item.tool_id).name }}
        </span>
        <span class="row-profile">{{ item.profile.name }} · {{ item.profile.model ?? '未选择模型' }}</span>
      </div>

      <div class="row-foot">
        <span class="row-status" :data-state="statusState(item.status)">
          <span class="status-dot" aria-hidden="true" />
          {{ statusLabel(item.status) }}
        </span>
        <span class="row-count">
          <MessageSquare :size="13" />
          {{ item.message_count }}
        </span>
        <Button
          variant="ghost"
          class="row-resume"
          :disabled="!item.resumable"
          :title="item.resumable ? '继续此对话' : '这个会话只能查看，不能继续'"
          @click="emit('resume', item.id)"
        >
          <RotateCcw :size="14" />
          <span>继续此对话</span>
        </Button>
      </div>

      <p v-if="!item.resumable" class="row-note">这个会话只能查看，不能继续。</p>
    </li>
    <li v-if="loading && items.length === 0" class="list-state">加载历史…</li>
  </ul>
</template>

<style scoped>
.history-list {
  display: flex;
  flex-direction: column;
  margin: 0;
  padding: 0;
  list-style: none;
}

.history-row {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  padding: var(--sp-3);
  border-block-end: var(--bw) solid var(--border);
}

.history-row.is-selected {
  background: var(--accent-bg);
}

.row-head {
  display: flex;
  align-items: flex-start;
  gap: var(--sp-1);
}

.row-select {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  gap: var(--sp-1);
  min-inline-size: 0;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--text);
  text-align: start;
}

.row-date {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.row-title {
  display: -webkit-box;
  overflow: hidden;
  font-size: var(--fs-sm);
  font-weight: 600;
  line-height: 1.4;
  overflow-wrap: anywhere;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.row-meta {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1) var(--sp-2);
  align-items: center;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.row-tool {
  display: inline-flex;
  gap: var(--sp-1);
  align-items: center;
}

.row-profile {
  min-inline-size: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row-foot {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  align-items: center;
}

.row-status {
  display: inline-flex;
  gap: var(--sp-1);
  align-items: center;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.status-dot {
  inline-size: var(--sp-2);
  block-size: var(--sp-2);
  border-radius: var(--r-pill);
  background: var(--border-strong);
}

.row-status[data-state='active'] .status-dot {
  background: var(--ok);
}

.row-status[data-state='interrupted'] .status-dot {
  background: var(--warn);
}

.row-count {
  display: inline-flex;
  gap: var(--sp-1);
  align-items: center;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.row-resume {
  margin-inline-start: auto;
}

.row-note {
  margin: 0;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.list-state {
  padding: var(--sp-4);
  color: var(--text-dim);
  font-size: var(--fs-sm);
}
</style>
