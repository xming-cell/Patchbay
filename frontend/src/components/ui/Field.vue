<script setup lang="ts">
defineOptions({ name: 'UiField' })
defineProps<{
  label: string
  hint?: string
  error?: string
  forId?: string
}>()
</script>

<template>
  <label class="field" :for="forId">
    <span class="field-label">{{ label }}</span>
    <slot />
    <span v-if="error" class="field-error" role="alert">{{ error }}</span>
    <span v-else-if="hint" class="field-hint">{{ hint }}</span>
  </label>
</template>

<style scoped>
.field {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
  min-inline-size: 0;
}

.field-label {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.field-hint {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.field-error {
  color: var(--danger);
  font-size: var(--fs-xs);
}
</style>
