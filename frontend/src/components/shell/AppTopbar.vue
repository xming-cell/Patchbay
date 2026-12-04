<script setup lang="ts">
import { computed } from 'vue'
import { History, Plus, Settings } from 'lucide-vue-next'
import Button from '../ui/Button.vue'
import ToolLogo from './ToolLogo.vue'
import { claudeCodeTool } from '../../modules/tools'
import { useProfilesStore } from '../../stores/profiles'
import { useShellStore } from '../../stores/shell'

const profiles = useProfilesStore()
const shell = useShellStore()

const profileName = computed(() => {
  if (profiles.loading) return '加载中…'
  if (profiles.unauthorized) return '未授权'
  return profiles.defaultProfile?.name ?? '未配置'
})

const modelName = computed(() => {
  const model = profiles.defaultProfile?.model_map.main
  return model && model.length > 0 ? model : '未选择模型'
})
</script>

<template>
  <header class="topbar">
    <div class="topbar-left">
      <ToolLogo :tool="claudeCodeTool" size="sm" />
      <span class="tool-name">{{ claudeCodeTool.name }}</span>
      <span class="dot" aria-hidden="true">·</span>
      <span class="profile-name" :title="profileName">{{ profileName }}</span>
      <span class="model-name" :title="modelName">{{ modelName }}</span>
    </div>

    <div class="topbar-actions">
      <Button
        size="icon"
        variant="ghost"
        title="配置"
        aria-label="打开配置"
        @click="shell.openConfig"
      >
        <Settings :size="16" />
      </Button>
      <Button
        variant="primary"
        disabled
        title="对话后端尚未接入"
        class="new-btn"
      >
        <Plus :size="16" />
        <span class="new-label">新建</span>
      </Button>
      <Button
        size="icon"
        variant="ghost"
        disabled
        title="历史尚未接入"
        aria-label="历史"
      >
        <History :size="16" />
      </Button>
    </div>
  </header>
</template>

<style scoped>
.topbar {
  display: flex;
  align-items: center;
  gap: var(--sp-4);
  block-size: var(--topbar-h);
  padding-inline: var(--sp-4);
  border-block-end: var(--bw) solid var(--border);
  background: var(--surface);
  flex: 0 0 auto;
}

.topbar-left {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  min-inline-size: 0;
}

.tool-name {
  font-size: var(--fs-base);
  font-weight: 600;
  white-space: nowrap;
}

.dot {
  color: var(--border-strong);
}

.profile-name,
.model-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.profile-name {
  max-inline-size: 12rem;
}

.model-name {
  max-inline-size: 16rem;
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  margin-inline-start: auto;
}

@media (max-width: 75rem) {
  .new-label {
    display: none;
  }

  .new-btn {
    inline-size: var(--control-h);
    padding: 0;
  }
}
</style>
