<script setup lang="ts">
defineOptions({ name: 'UiPageHeader' })

defineProps<{
  title: string
  badge?: string
  lead: string
}>()
</script>

<template>
  <header class="page-head">
    <div class="title-block">
      <div class="title-row">
        <h1>{{ title }}</h1>
        <span v-if="badge" class="readonly-badge">{{ badge }}</span>
      </div>
      <p class="lead">{{ lead }}</p>
    </div>
    <div v-if="$slots.actions" class="head-actions">
      <slot name="actions" />
    </div>
  </header>
</template>

<style scoped>
.page-head {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-3);
  align-items: flex-end;
  justify-content: space-between;
}

.title-block {
  min-inline-size: 0;
}

.title-row {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
}

.title-row h1 {
  margin: 0;
  font-size: var(--fs-xl);
  letter-spacing: 0;
}

.readonly-badge {
  padding: 0 var(--sp-2);
  border: var(--bw) solid var(--border-strong);
  border-radius: var(--r-pill);
  color: var(--text-dim);
  font-size: var(--fs-xs);
  line-height: var(--sp-5);
}

.lead {
  margin: var(--sp-1) 0 0;
  color: var(--text-dim);
  font-size: var(--fs-sm);
}

.head-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-3);
  align-items: center;
}
</style>
