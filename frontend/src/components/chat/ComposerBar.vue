<script setup lang="ts">
import { nextTick, ref } from 'vue'
import { ArrowUp, LoaderCircle, Paperclip, Square } from 'lucide-vue-next'
import Button from '../ui/Button.vue'
import FilePicker from './FilePicker.vue'

const props = withDefaults(
  defineProps<{
    modelValue: string
    disabled?: boolean
    workspace?: string | null
    canSend?: boolean
    opening?: boolean
    streaming?: boolean
    stopping?: boolean
    placeholder?: string
  }>(),
  {
    disabled: false,
    workspace: null,
    canSend: false,
    opening: false,
    streaming: false,
    stopping: false,
    placeholder: '输入消息，Enter 发送，Shift+Enter 换行',
  },
)

const emit = defineEmits<{
  'update:modelValue': [value: string]
  send: []
  stop: []
}>()

const textarea = ref<HTMLTextAreaElement | null>(null)
const pickerOpen = ref(false)

function onInput(event: Event): void {
  const target = event.target as HTMLTextAreaElement | null
  emit('update:modelValue', target?.value ?? '')
}

function openPicker(): void {
  if (props.disabled || props.opening || props.streaming || !props.workspace) {
    return
  }
  pickerOpen.value = true
}

function insertReference(relativePath: string): void {
  const element = textarea.value
  const value = props.modelValue
  const start = element?.selectionStart ?? value.length
  const end = element?.selectionEnd ?? value.length
  const snippet = '@' + relativePath
  const insertion = /^\s/.test(value.slice(end)) ? snippet : snippet + ' '
  emit('update:modelValue', value.slice(0, start) + insertion + value.slice(end))
  const caret = start + insertion.length
  void nextTick(() => {
    element?.focus()
    element?.setSelectionRange(caret, caret)
  })
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key !== 'Enter' || event.shiftKey) {
    return
  }
  if (event.isComposing || event.keyCode === 229) {
    return
  }
  event.preventDefault()
  if (props.canSend && !props.opening && !props.streaming) {
    emit('send')
  }
}

function onSubmit(): void {
  if (props.opening) {
    return
  }
  if (props.streaming) {
    if (!props.stopping) {
      emit('stop')
    }
    return
  }
  if (props.canSend) {
    emit('send')
  }
}
</script>

<template>
  <form class="composer" aria-label="消息输入" @submit.prevent="onSubmit">
    <textarea
      ref="textarea"
      class="composer-input"
      rows="2"
      :value="modelValue"
      :disabled="disabled"
      :placeholder="placeholder"
      aria-label="消息输入"
      @input="onInput"
      @keydown="onKeydown"
    />
    <div class="composer-bar">
      <Button
        variant="ghost"
        :disabled="disabled || opening || streaming || !workspace"
        title="插入 @ 文件引用"
        @click="openPicker"
      >
        <Paperclip :size="16" />
        <span>@文件</span>
      </Button>
      <span class="composer-spacer" />
      <slot name="meta" />
      <Button
        size="icon"
        :variant="streaming || opening ? 'ghost' : 'primary'"
        :disabled="opening || (streaming ? stopping : !canSend)"
        :title="opening ? '正在发送' : streaming ? '停止生成' : '发送'"
        :aria-label="opening ? '正在发送' : streaming ? '停止' : '发送'"
        @click="onSubmit"
      >
        <LoaderCircle v-if="opening" :size="16" class="opening-icon" />
        <Square v-else-if="streaming" :size="14" />
        <ArrowUp v-else :size="16" />
      </Button>
    </div>
  </form>
  <FilePicker
    :open="pickerOpen"
    :root="workspace ?? null"
    @close="pickerOpen = false"
    @pick="insertReference"
  />
</template>

<style scoped>
.composer {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  flex: 0 0 auto;
  min-block-size: var(--composer-min-h);
  margin: 0 var(--sp-4) var(--sp-4);
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface);
}

.composer:focus-within {
  border-color: var(--border-strong);
}

.composer-input {
  inline-size: 100%;
  max-block-size: 14rem;
  min-block-size: 2.8rem;
  padding: 0;
  border: 0;
  outline: none;
  background: transparent;
  color: var(--text);
  font-family: var(--font-sans);
  font-size: var(--fs-base);
  line-height: 1.55;
  resize: none;
}

.composer-input::placeholder {
  color: var(--text-dim);
}

.composer-input:disabled {
  cursor: not-allowed;
}

.opening-icon {
  animation: opening-spin 1s linear infinite;
}

@keyframes opening-spin {
  to {
    transform: rotate(360deg);
  }
}

.composer-bar {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  min-inline-size: 0;
}

.composer-spacer {
  flex: 1 1 auto;
}
</style>
