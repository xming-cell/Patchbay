<script setup lang="ts">
defineOptions({ name: 'UiPageState' })

withDefaults(
  defineProps<{
    state: 'loading' | 'error' | 'empty' | 'no-match'
    message?: string
    loadingRows?: number
    testId?: string
  }>(),
  {
    message: '',
    loadingRows: 6,
    testId: undefined,
  },
)
</script>

<template>
  <div v-if="state === 'loading'" class="skeleton" :data-testid="testId" aria-busy="true">
    <div v-for="row in loadingRows" :key="row" class="skeleton-row" />
  </div>
  <section v-else-if="state === 'error'" class="state error" :data-testid="testId" role="alert">
    <span>{{ message }}</span>
    <slot name="action" />
  </section>
  <section v-else class="state empty" :data-testid="testId">
    <p>{{ message }}</p>
    <slot name="action" />
  </section>
</template>

<style scoped>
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
  block-size: var(--row-h-lg);
  border-radius: var(--r-md);
  background: var(--surface-2);
  animation: pulse 1.2s ease-in-out infinite;
}

.state {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-3);
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
}

.empty {
  flex-direction: column;
  align-items: flex-start;
  border-style: dashed;
  background: var(--surface);
  color: var(--text-dim);
}

.empty p {
  margin: 0;
  color: var(--text);
}

.error {
  border-inline-start: calc(var(--bw) * 3) solid var(--danger);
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
</style>
