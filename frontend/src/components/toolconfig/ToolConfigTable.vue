<script setup lang="ts">
import { ref } from 'vue'

import type { ToolConfigSource } from '../../api/toolConfig'
import JsonViewer from '../ui/JsonViewer.vue'

const props = defineProps<{
  sources: ToolConfigSource[]
  copiedKey: string | null
}>()

const emit = defineEmits<{
  copy: [value: string, key: string]
}>()

const expandedIds = ref<string[]>([])
const revealedIds = ref<string[]>([])

const KIND_LABELS: Record<ToolConfigSource['kind'], string> = {
  machine: '本机',
  project: '项目',
  ccswitch: 'CC Switch',
}

function isExpanded(id: string): boolean {
  return expandedIds.value.includes(id)
}

function toggle(id: string): void {
  expandedIds.value = isExpanded(id)
    ? expandedIds.value.filter((item) => item !== id)
    : [...expandedIds.value, id]
}

function isRevealed(id: string): boolean {
  return revealedIds.value.includes(id)
}

function toggleReveal(id: string): void {
  revealedIds.value = isRevealed(id)
    ? revealedIds.value.filter((item) => item !== id)
    : [...revealedIds.value, id]
}

function kindLabel(source: ToolConfigSource): string {
  return KIND_LABELS[source.kind]
}

function stateLabel(source: ToolConfigSource): string {
  if (source.state === 'parsed') {
    return '已解析'
  }
  if (source.state === 'error') {
    return '读取失败'
  }
  return '缺失'
}

function displayContent(source: ToolConfigSource): ToolConfigSource['content'] {
  return isRevealed(source.id) ? source.raw_content : source.content
}

function canReveal(source: ToolConfigSource): boolean {
  return source.masked && source.state === 'parsed'
}

function copyPath(source: ToolConfigSource): void {
  const value = source.path || source.display_path
  if (value !== '') {
    emit('copy', value, 'path:' + source.id)
  }
}

function copyContent(source: ToolConfigSource): void {
  const content = displayContent(source)
  emit('copy', JSON.stringify(content, null, 2) ?? 'null', 'content:' + source.id)
}

function pathValue(source: ToolConfigSource): string {
  return source.path || source.display_path || '（无可用路径）'
}

</script>

<template>
  <div class="source-table" data-testid="tool-config-table">
    <template v-for="source in props.sources" :key="source.id">
      <div class="source-row" :data-state="source.state" data-testid="source-row">
        <div class="source-name">
          <span class="kind-badge" :data-kind="source.kind" data-testid="source-kind">
            {{ kindLabel(source) }}
          </span>
          <span class="file-name">{{ source.file_name }}</span>
        </div>
        <div class="source-path">
          <code>{{ source.display_path || '—' }}</code>
          <span v-if="source.note" class="row-note" data-testid="source-note">{{ source.note }}</span>
        </div>
        <div class="source-state">
          <span class="state-badge" :data-state="source.state" data-testid="source-state">
            {{ stateLabel(source) }}
          </span>
          <span v-if="source.readonly" class="readonly-tag">只读</span>
        </div>
        <div class="row-actions">
          <button
            v-if="source.display_path"
            type="button"
            class="chip"
            :data-testid="'copy-path-' + source.id"
            :aria-label="'复制 ' + source.file_name + ' 路径'"
            @click="copyPath(source)"
          >
            {{ props.copiedKey === 'path:' + source.id ? '已复制' : '复制路径' }}
          </button>
          <button
            type="button"
            class="row-toggle"
            :aria-expanded="isExpanded(source.id)"
            :aria-label="(isExpanded(source.id) ? '折叠 ' : '展开 ') + source.file_name"
            :data-testid="'toggle-' + source.id"
            @click="toggle(source.id)"
          >
            <span aria-hidden="true">{{ isExpanded(source.id) ? '▾' : '▸' }}</span>
          </button>
        </div>
      </div>

      <div v-if="isExpanded(source.id)" class="source-detail" :data-testid="'detail-' + source.id">
        <div class="detail-head">
          <code class="full-path">{{ pathValue(source) }}</code>
          <button
            v-if="source.path"
            type="button"
            class="chip"
            :data-testid="'copy-full-path-' + source.id"
            :aria-label="'复制 ' + source.file_name + ' 完整路径'"
            @click="emit('copy', source.path, 'full-path:' + source.id)"
          >
            {{ props.copiedKey === 'full-path:' + source.id ? '已复制' : '复制' }}
          </button>
        </div>

        <div v-if="source.state === 'error'" class="detail-error" data-testid="source-error">
          {{ source.error }}
        </div>

        <p v-if="source.readonly && source.note" class="detail-hint" data-testid="source-note-detail">
          {{ source.note }}
        </p>

        <div class="detail-meta">
          <span v-if="source.fields_count !== null" data-testid="source-fields">
            {{ source.fields_count }} 个字段
          </span>
          <span v-if="source.truncated" class="flag" data-testid="source-truncated">已裁剪</span>
          <span v-if="source.size_bytes !== null">{{ source.size_bytes }} 字节</span>
        </div>

        <template v-if="source.state === 'parsed' && !source.readonly">
          <div class="detail-tools">
            <template v-if="canReveal(source)">
              <button
                type="button"
                class="chip"
                :aria-pressed="!isRevealed(source.id)"
                :data-testid="'mask-' + source.id"
                @click="toggleReveal(source.id)"
              >
                打码显示
              </button>
              <button
                type="button"
                class="chip"
                :aria-pressed="isRevealed(source.id)"
                :data-testid="'reveal-' + source.id"
                @click="toggleReveal(source.id)"
              >
                显示原文
              </button>
            </template>
            <button
              type="button"
              class="chip"
              :data-testid="'copy-content-' + source.id"
              @click="copyContent(source)"
            >
              {{ props.copiedKey === 'content:' + source.id ? '已复制' : '复制内容' }}
            </button>
          </div>
          <JsonViewer
            :value="displayContent(source)"
            :label="source.display_path || source.file_name"
          />
        </template>

        <p v-else-if="source.state === 'missing'" class="detail-hint">
          这个来源当前没有可读文件；创建后回到本页刷新即可看到。
        </p>
      </div>
    </template>
  </div>
</template>

<style scoped>
.source-table {
  overflow: hidden auto;
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface);
}

.source-row {
  display: grid;
  grid-template-columns: minmax(11rem, 1fr) minmax(0, 2fr) auto auto;
  align-items: center;
  gap: var(--sp-3);
  min-block-size: var(--row-h);
  padding: var(--sp-1) var(--sp-3);
  border-block-start: var(--bw) solid var(--border);
}

.source-row:first-child {
  border-block-start: 0;
}

.source-row[data-state='error'] {
  background: var(--danger-bg);
  box-shadow: inset calc(var(--bw) * 3) 0 0 var(--danger);
}

.source-row[data-state='missing'] .file-name {
  color: var(--text-dim);
}

.source-name,
.source-state,
.row-actions,
.detail-head,
.detail-tools,
.detail-meta {
  display: flex;
  align-items: center;
}

.source-name {
  gap: var(--sp-2);
  min-inline-size: 0;
}

.file-name {
  overflow: hidden;
  font-family: var(--font-mono);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.source-path {
  display: flex;
  flex-direction: column;
  min-inline-size: 0;
  gap: var(--sp-1);
}

.source-path code {
  overflow: hidden;
  color: var(--text-dim);
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row-note {
  overflow: hidden;
  color: var(--text-dim);
  font-size: var(--fs-xs);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.source-state {
  gap: var(--sp-2);
}

.kind-badge,
.state-badge,
.readonly-tag {
  padding-inline: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-pill);
  font-size: var(--fs-xs);
  line-height: var(--sp-5);
  white-space: nowrap;
}

.kind-badge[data-kind='machine'] {
  border-color: var(--border-strong);
  color: var(--text-dim);
}

.kind-badge[data-kind='project'] {
  border-color: var(--accent-border);
  background: var(--accent-bg);
  color: var(--text-h);
}

.kind-badge[data-kind='ccswitch'] {
  border-color: var(--warn);
  background: var(--warn-bg);
  color: var(--warn);
}

.state-badge[data-state='parsed'] {
  border-color: var(--ok);
  color: var(--ok);
}

.state-badge[data-state='missing'] {
  color: var(--text-dim);
}

.state-badge[data-state='error'] {
  border-color: var(--danger);
  background: var(--danger-bg);
  color: var(--danger);
}

.readonly-tag {
  color: var(--text-dim);
}

.row-actions {
  justify-content: flex-end;
  gap: var(--sp-1);
}

.chip {
  min-block-size: var(--sp-6);
  padding-inline: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  background: var(--surface-2);
  color: var(--text);
  font-size: var(--fs-xs);
  white-space: nowrap;
  transition: border-color var(--dur-fast) ease;
}

.chip:hover {
  border-color: var(--border-strong);
}

.chip[aria-pressed='true'] {
  border-color: var(--accent-border);
  background: var(--accent-bg);
  color: var(--text-h);
}

.row-toggle {
  min-inline-size: var(--sp-6);
  min-block-size: var(--sp-6);
  border: 0;
  border-radius: var(--r-sm);
  background: transparent;
  color: var(--text-dim);
  font-size: var(--fs-base);
  transition: color var(--dur-fast) ease;
}

.row-toggle:hover {
  color: var(--text);
}

.source-detail {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  padding: var(--sp-3);
  border-block-start: var(--bw) solid var(--border);
  background: var(--surface-2);
}

.detail-head {
  justify-content: space-between;
  gap: var(--sp-3);
}

.full-path {
  overflow-wrap: anywhere;
  color: var(--text);
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
}

.detail-meta {
  gap: var(--sp-3);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.flag {
  padding-inline: var(--sp-1);
  border: var(--bw) solid var(--warn);
  border-radius: var(--r-sm);
  color: var(--warn);
}

.detail-error {
  padding: var(--sp-2);
  border: var(--bw) solid var(--danger);
  border-radius: var(--r-sm);
  background: var(--danger-bg);
  color: var(--text);
  font-size: var(--fs-sm);
}

.detail-hint {
  color: var(--text-dim);
  font-size: var(--fs-sm);
}

.detail-tools {
  flex-wrap: wrap;
  gap: var(--sp-2);
}

.detail-tools .chip[aria-pressed='false'] {
  color: var(--text-dim);
}
</style>
