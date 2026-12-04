<script setup lang="ts">
import { ref, watch } from 'vue'
import type { ToolDefinition } from '../../modules/tools'

const props = withDefaults(
  defineProps<{
    tool: ToolDefinition
    size?: 'sm' | 'md' | 'lg'
  }>(),
  { size: 'sm' },
)

const failed = ref(false)

watch(
  () => props.tool.logo,
  () => {
    failed.value = false
  },
)
</script>

<template>
  <img
    v-if="!failed"
    :src="tool.logo"
    :alt="tool.name"
    class="tool-logo"
    :class="`logo-${size}`"
    @error="failed = true"
  />
  <span
    v-else
    class="tool-mono"
    :class="[`logo-${size}`, `mono-${size}`]"
    role="img"
    :aria-label="tool.name"
  >
    {{ tool.monogram }}
  </span>
</template>

<style scoped>
.tool-logo {
  display: block;
  object-fit: contain;
  flex: 0 0 auto;
}

.logo-sm {
  inline-size: var(--logo-sm);
  block-size: var(--logo-sm);
}

.logo-md {
  inline-size: var(--logo-md);
  block-size: var(--logo-md);
}

.logo-lg {
  inline-size: var(--logo-lg);
  block-size: var(--logo-lg);
}

.tool-mono {
  display: grid;
  place-items: center;
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  color: var(--text-dim);
  font-weight: 600;
  line-height: 1;
  flex: 0 0 auto;
}

.mono-sm {
  font-size: var(--fs-xs);
}

.mono-md {
  font-size: var(--fs-sm);
}

.mono-lg {
  font-size: var(--fs-base);
}
</style>
