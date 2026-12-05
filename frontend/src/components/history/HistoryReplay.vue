<script setup lang="ts">
import { computed } from 'vue'
import { ArrowLeft, RotateCcw } from 'lucide-vue-next'
import Button from '../ui/Button.vue'
import MessageBubble from '../chat/MessageBubble.vue'
import ProcessTrace from '../chat/ProcessTrace.vue'
import ToolLogo from '../shell/ToolLogo.vue'
import { defaultTool, toolById } from '../../modules/tools'
import type { HistoryDetail, HistoryStatus } from '../../api/history'
import { transcriptItemsFromHistory } from '../../stores/chatEvents'
import { buildTimeline } from '../../utils/timeline'

const props = defineProps<{
  detail: HistoryDetail | null
  loading: boolean
  error: string | null
  resumeError: string | null
  resumeErrorCode: string | null
  resuming: boolean
}>()

const emit = defineEmits<{ back: []; resume: [] }>()

const tool = computed(() =>
  props.detail ? toolById(props.detail.tool_id) ?? defaultTool : defaultTool,
)
const items = computed(() =>
  props.detail ? transcriptItemsFromHistory(props.detail.messages) : [],
)
const timeline = computed(() => buildTimeline(items.value, { live: false }))

function statusLabel(status: HistoryStatus): string {
  if (status === 'active') return '进行中'
  if (status === 'interrupted') return '已中断'
  return '已结束'
}

function formatDate(value: string): string {
  return value.slice(0, 10)
}
</script>

<template>
  <section class="replay" aria-live="polite">
    <p v-if="loading" class="replay-state">加载会话…</p>
    <div v-else-if="error" class="replay-state replay-error" role="alert">
      <p>无法读取这个会话。</p>
      <code>{{ error }}</code>
    </div>
    <div v-else-if="!detail" class="replay-state">
      <p>选择左侧的一条会话，查看只读回放。</p>
    </div>
    <template v-else>
      <header class="replay-head">
        <div class="replay-head-main">
          <div class="replay-title-row">
            <h2>{{ detail.title }}</h2>
            <span class="replay-status" :data-state="detail.status">
              {{ statusLabel(detail.status) }}
            </span>
          </div>
          <div class="replay-meta">
            <span class="meta-tool">
              <ToolLogo :tool="tool" size="sm" />
              {{ tool.name }}
            </span>
            <span>{{ detail.profile.name }}</span>
            <span>{{ detail.profile.model ?? '未选择模型' }}</span>
            <span v-if="detail.profile.effort">Effort: {{ detail.profile.effort }}</span>
            <span>CLI {{ detail.cli_version }}</span>
            <span>{{ formatDate(detail.created_at) }}</span>
          </div>
          <p class="replay-cwd">{{ detail.cwd }}</p>
        </div>
        <div class="replay-actions">
          <Button variant="ghost" class="back-btn" @click="emit('back')">
            <ArrowLeft :size="15" />
            <span>返回列表</span>
          </Button>
          <Button
            variant="primary"
            :disabled="!detail.resumable || resuming"
            :title="detail.resumable ? '继续此对话' : '这个会话只能查看，不能继续'"
            @click="emit('resume')"
          >
            <RotateCcw :size="15" />
            <span>{{ resuming ? '正在恢复…' : '继续此对话' }}</span>
          </Button>
        </div>
      </header>

      <p v-if="!detail.resumable" class="replay-note">这个会话只能查看，不能继续。</p>
      <div v-if="resumeError" class="resume-error" role="alert">
        <p>无法继续：{{ resumeError }}</p>
        <code v-if="resumeErrorCode">{{ resumeErrorCode }}</code>
      </div>

      <div class="replay-messages" role="log" aria-label="历史消息">
        <template v-for="entry in timeline" :key="entry.id">
          <MessageBubble v-if="entry.kind === 'user'" role="user" :text="entry.text" />
          <ProcessTrace
            v-else-if="entry.trace.length > 0"
            :trace="entry.trace"
            :live="false"
            :answer="entry.answer"
          />
          <MessageBubble
            v-else-if="entry.answer"
            role="assistant"
            :text="entry.answer.text"
          />
        </template>
        <p v-if="items.length === 0" class="replay-state">这条会话还没有消息。</p>
      </div>
    </template>
  </section>
</template>

<style scoped>
.replay {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  min-inline-size: 0;
  min-block-size: 0;
  block-size: 100%;
}

.replay-state {
  display: flex;
  flex: 1 1 auto;
  align-items: center;
  justify-content: center;
  padding: var(--sp-6);
  color: var(--text-dim);
  text-align: center;
}

.replay-error {
  flex-direction: column;
  gap: var(--sp-2);
}

.replay-error p,
.resume-error p {
  margin: 0;
}

.replay-head {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-3);
  align-items: flex-start;
  justify-content: space-between;
  padding: var(--sp-4);
  border-block-end: var(--bw) solid var(--border);
}

.replay-head-main {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  min-inline-size: 0;
}

.replay-title-row {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  align-items: baseline;
}

.replay-title-row h2 {
  margin: 0;
  font-size: var(--fs-lg);
  line-height: 1.35;
  overflow-wrap: anywhere;
}

.replay-status {
  padding: 0 var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-pill);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.replay-status[data-state='active'] {
  border-color: var(--ok);
  color: var(--ok);
}

.replay-status[data-state='interrupted'] {
  border-color: var(--warn);
  color: var(--warn);
}

.replay-meta {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1) var(--sp-3);
  align-items: center;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.meta-tool {
  display: inline-flex;
  gap: var(--sp-1);
  align-items: center;
}

.replay-cwd {
  margin: 0;
  color: var(--text-dim);
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
  overflow-wrap: anywhere;
}

.replay-actions {
  display: flex;
  gap: var(--sp-2);
  align-items: center;
}

.back-btn {
  display: none;
}

.replay-note {
  margin: 0;
  padding: var(--sp-2) var(--sp-4);
  border-block-end: var(--bw) solid var(--border);
  background: var(--surface-2);
  color: var(--text-dim);
  font-size: var(--fs-sm);
}

.resume-error {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  align-items: baseline;
  padding: var(--sp-2) var(--sp-4);
  border-block-end: var(--bw) solid var(--danger);
  background: var(--surface-2);
  color: var(--danger);
  font-size: var(--fs-sm);
}

.resume-error code {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.replay-messages {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  gap: var(--sp-3);
  min-block-size: 0;
  padding: var(--sp-4);
  overflow: auto;
}

@media (max-width: 56.25rem) {
  .back-btn {
    display: inline-flex;
  }
}
</style>
