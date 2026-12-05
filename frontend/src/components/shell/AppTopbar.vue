<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { AlertTriangle, FolderOpen, History, Plus, Settings } from 'lucide-vue-next'
import Button from '../ui/Button.vue'
import ToolLogo from './ToolLogo.vue'
import { claudeCodeTool } from '../../modules/tools'
import type { DoctorState } from '../../stores/profiles'
import { useProfilesStore } from '../../stores/profiles'
import { useShellStore } from '../../stores/shell'

const props = withDefaults(
  defineProps<{
    workspaceName?: string | null
    workspaceLocked?: boolean
    profileName?: string | null
    modelName?: string | null
    doctorState?: DoctorState
  }>(),
  {
    workspaceName: null,
    workspaceLocked: false,
    profileName: null,
    modelName: null,
    doctorState: 'untested',
  },
)

const emit = defineEmits<{
  'pick-workspace': []
  'new-chat': []
  config: []
}>()

const profiles = useProfilesStore()
const shell = useShellStore()
const router = useRouter()

const resolvedProfileName = computed(() => {
  if (props.profileName) {
    return props.profileName
  }
  if (profiles.loading) return '加载中…'
  if (profiles.unauthorized) return '未授权'
  return profiles.defaultProfile?.name ?? '未配置'
})

const resolvedModelName = computed(() => {
  if (props.modelName) {
    return props.modelName
  }
  const model = profiles.defaultProfile?.model_map.main
  return model && model.length > 0 ? model : '未选择模型'
})

function openConfig(): void {
  emit('config')
  shell.openConfig()
}
</script>

<template>
  <header class="topbar">
    <div class="topbar-left">
      <ToolLogo :tool="claudeCodeTool" size="sm" />
      <span class="tool-name">{{ claudeCodeTool.name }}</span>
      <span class="dot" aria-hidden="true">·</span>
      <button
        type="button"
        class="workspace-chip"
        :disabled="workspaceLocked"
        :title="workspaceLocked ? '首条消息后工作区已锁定' : '选择工作区'"
        @click="emit('pick-workspace')"
      >
        <FolderOpen :size="14" />
        <span class="workspace-name">{{ workspaceName ?? '选择工作区' }}</span>
      </button>
      <span class="dot" aria-hidden="true">·</span>
      <span class="profile-name" :title="resolvedProfileName">{{ resolvedProfileName }}</span>
      <span class="model-name" :title="resolvedModelName">{{ resolvedModelName }}</span>
      <span
        v-if="doctorState === 'fail'"
        class="doctor-fail"
        title="Doctor 未通过，仅提示，不阻止发送"
      >
        <AlertTriangle :size="13" />
        <span>Doctor 未通过</span>
      </span>
    </div>

    <div class="topbar-actions">
      <Button
        size="icon"
        variant="ghost"
        title="配置"
        aria-label="打开配置"
        @click="openConfig"
      >
        <Settings :size="16" />
      </Button>
      <Button
        variant="primary"
        title="新建对话"
        class="new-btn"
        @click="emit('new-chat')"
      >
        <Plus :size="16" />
        <span class="new-label">新建</span>
      </Button>
      <Button
        size="icon"
        variant="ghost"
        title="历史"
        aria-label="历史"
        @click="router.push('/history')"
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

.workspace-chip {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-1);
  max-inline-size: 13rem;
  block-size: var(--control-h);
  padding-inline: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-pill);
  background: var(--surface-2);
  color: var(--text);
  font-size: var(--fs-xs);
  flex: 0 0 auto;
}

.workspace-chip:hover:not(:disabled) {
  border-color: var(--border-strong);
}

.workspace-chip:disabled {
  opacity: 0.6;
}

.workspace-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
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

.doctor-fail {
  display: inline-flex;
  align-items: center;
  gap: 0.1875rem;
  color: var(--warn);
  font-size: var(--fs-xs);
  white-space: nowrap;
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  margin-inline-start: auto;
}

@media (max-width: 75rem) {
  .profile-name,
  .model-name {
    display: none;
  }

  .new-label {
    display: none;
  }

  .new-btn {
    inline-size: var(--control-h);
    padding: 0;
  }
}
</style>
