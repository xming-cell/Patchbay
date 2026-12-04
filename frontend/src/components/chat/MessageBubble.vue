<script setup lang="ts">
import MarkdownBody from './MarkdownBody.vue'

defineProps<{
  role: 'user' | 'assistant'
  text: string
}>()
</script>

<template>
  <article class="bubble" :class="'bubble-' + role">
    <div v-if="role === 'user'" class="user-text">{{ text }}</div>
    <MarkdownBody v-else :text="text" />
  </article>
</template>

<style scoped>
.bubble {
  display: flex;
  flex-direction: column;
  max-inline-size: min(46rem, 88%);
  min-inline-size: 0;
}

.bubble-user {
  align-self: flex-end;
  padding: var(--sp-2) var(--sp-3);
  border: var(--bw) solid var(--accent-border);
  border-radius: var(--r-lg);
  background: var(--accent-bg);
}

.bubble-assistant {
  align-self: flex-start;
  color: var(--text);
}

.user-text {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  line-height: 1.55;
}
</style>
