<script setup lang="ts">
defineProps<{ title: string; description: string }>()
</script>

<template>
  <main class="coming-soon">
    <h1>{{ title }}</h1>
    <p class="lead">{{ description }}</p>
    <p class="hint">入口已就位，这一页会在后续任务卡里落地。</p>
  </main>
</template>

<style scoped>
.coming-soon {
  box-sizing: border-box;
  max-inline-size: 72rem;
  margin: 0;
  padding: var(--sp-5);
  text-align: start;
}

.coming-soon h1 {
  margin: 0 0 var(--sp-2);
  font-size: var(--fs-xl);
  letter-spacing: 0;
}

.lead {
  margin: 0 0 var(--sp-3);
  color: var(--text);
  font-size: var(--fs-sm);
}

.hint {
  margin: 0;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}
</style>
