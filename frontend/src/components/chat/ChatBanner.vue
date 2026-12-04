<script setup lang="ts">
import { AlertCircle } from 'lucide-vue-next'
import Button from '../ui/Button.vue'

withDefaults(
  defineProps<{
    message: string | null
    showConfig?: boolean
  }>(),
  { showConfig: false },
)

const emit = defineEmits<{ config: [] }>()
</script>

<template>
  <div v-if="message" class="chat-banner" role="alert">
    <AlertCircle :size="16" class="banner-icon" />
    <span class="banner-text">{{ message }}</span>
    <Button v-if="showConfig" variant="ghost" @click="emit('config')">打开配置</Button>
  </div>
</template>

<style scoped>
.chat-banner {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  margin: 0 var(--sp-4) var(--sp-2);
  padding: var(--sp-2) var(--sp-3);
  border: var(--bw) solid var(--danger);
  border-radius: var(--r-md);
  background: color-mix(in srgb, var(--danger) 8%, var(--surface));
  color: var(--text);
  font-size: var(--fs-sm);
  flex: 0 0 auto;
}

.banner-icon {
  color: var(--danger);
  flex: 0 0 auto;
}

.banner-text {
  flex: 1 1 auto;
  min-inline-size: 0;
  line-height: 1.45;
}
</style>
