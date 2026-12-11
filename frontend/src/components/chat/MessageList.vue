<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import Button from '../ui/Button.vue'
import MessageBubble from './MessageBubble.vue'
import ProcessTrace from './ProcessTrace.vue'
import type { TranscriptItem } from '../../stores/chatEvents'
import { buildTimeline } from '../../utils/timeline'

const props = withDefaults(
  defineProps<{
    items: TranscriptItem[]
    live: boolean
    canRetry: boolean
    retryNeedsNewConversation: boolean
    turnError?: string | null
    showConfig?: boolean
  }>(),
  { turnError: null, showConfig: false },
)

const emit = defineEmits<{ retry: []; 'new-chat': []; config: [] }>()
const scroller = ref<HTMLElement | null>(null)
const timeline = computed(() => buildTimeline(props.items, { live: props.live }))
const lastItem = computed(() => props.items[props.items.length - 1] ?? null)
const showPending = computed(
  () =>
    props.live &&
    lastItem.value?.kind === 'message' &&
    lastItem.value.role === 'user',
)
const failureMessage = computed(() => {
  if (props.turnError) {
    return props.turnError
  }
  return props.retryNeedsNewConversation
    ? '这个会话已经结束。'
    : '本次没有生成内容，可以重试。'
})

watch(
  () => props.items,
  async () => {
    await nextTick()
    const element = scroller.value
    if (element) {
      element.scrollTop = element.scrollHeight
    }
  },
  { deep: true },
)
</script>

<template>
  <div ref="scroller" class="message-list" role="log" aria-live="polite">
    <template v-for="entry in timeline" :key="entry.id">
      <MessageBubble v-if="entry.kind === 'user'" role="user" :text="entry.text" />
      <ProcessTrace
        v-else-if="entry.trace.length > 0"
        :trace="entry.trace"
        :live="entry.live"
        :answer="entry.answer"
      />
      <MessageBubble
        v-else-if="entry.answer"
        role="assistant"
        :text="entry.answer.text"
      />
    </template>

    <div v-if="showPending" class="pending-row" role="status">正在思考…</div>
    <div
      v-if="turnError || canRetry || retryNeedsNewConversation"
      class="retry-row"
      role="alert"
    >
      <span class="retry-hint">{{ failureMessage }}</span>
      <Button v-if="showConfig" variant="ghost" @click="emit('config')">打开配置</Button>
      <Button v-if="canRetry" variant="ghost" @click="emit('retry')">重试</Button>
      <Button v-else-if="retryNeedsNewConversation" variant="ghost" @click="emit('new-chat')">
        新建对话
      </Button>
    </div>
  </div>
</template>

<style scoped>
.message-list {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  gap: var(--sp-4);
  min-block-size: 0;
  overflow: auto;
  padding: var(--sp-5) var(--sp-5) var(--sp-4);
}

.retry-row {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-2) var(--sp-3);
  border: var(--bw) dashed var(--border);
  border-radius: var(--r-md);
  color: var(--text-dim);
  font-size: var(--fs-sm);
}

.retry-hint {
  flex: 1 1 auto;
}

.pending-row {
  align-self: flex-start;
  padding: var(--sp-2) var(--sp-3);
  color: var(--text-dim);
  font-size: var(--fs-sm);
}
</style>
