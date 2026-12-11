<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RotateCcw } from 'lucide-vue-next'
import AppTopbar from '../components/shell/AppTopbar.vue'
import ToolRail from '../components/shell/ToolRail.vue'
import ChatBanner from '../components/chat/ChatBanner.vue'
import ChatEmpty from '../components/chat/ChatEmpty.vue'
import OnboardingWizard from '../components/onboarding/OnboardingWizard.vue'
import ComposerBar from '../components/chat/ComposerBar.vue'
import MessageList from '../components/chat/MessageList.vue'
import ModelMenu from '../components/chat/ModelMenu.vue'
import WorkspacePicker from '../components/chat/WorkspacePicker.vue'
import { defaultTool } from '../modules/tools'
import { getLocalToken, onLocalTokenChange } from '../api/profiles'
import type { EffortLevel } from '../api/profiles'
import { useChatStore } from '../stores/chat'
import { useProfilesStore } from '../stores/profiles'
import { useShellStore } from '../stores/shell'
import { useWorkspacesStore } from '../stores/workspaces'

const profiles = useProfilesStore()
const shell = useShellStore()
const chat = useChatStore()
const workspaces = useWorkspacesStore()

const selectedToolId = ref(defaultTool.id)
const composerText = ref('')
const workspacePickerOpen = ref(false)
const tokenPresent = ref(Boolean(getLocalToken()))

const stopTokenWatch = onLocalTokenChange(() => {
  tokenPresent.value = Boolean(getLocalToken())
})
onBeforeUnmount(stopTokenWatch)

const activeProfile = computed(
  () =>
    profiles.profiles.find((profile) => profile.id === chat.profileId) ??
    profiles.defaultProfile,
)

const profileName = computed(() => activeProfile.value?.name ?? null)
const modelLabel = computed(() => {
  if (chat.model) {
    return chat.model
  }
  return activeProfile.value?.model_map.main ?? '未选择模型'
})
const doctorState = computed(() =>
  chat.profileId ? profiles.doctorState(chat.profileId) : 'untested',
)
const configured = computed(() => profiles.defaultProfile !== null)
const hasSession = computed(() => chat.transcript.sessionId !== null)
const canCompose = computed(
  () =>
    (configured.value || hasSession.value) &&
    tokenPresent.value &&
    !profiles.unauthorized,
)
const canSend = computed(
  () =>
    canCompose.value &&
    workspaces.current !== null &&
    composerText.value.trim().length > 0 &&
    !chat.busy,
)
const composerDisabled = computed(
  () => !canCompose.value || workspaces.current === null,
)
const showConfigAction = computed(
  () =>
    !configured.value ||
    profiles.unauthorized ||
    !tokenPresent.value ||
    chat.unauthorized ||
    chat.errorCode === 'no_credentials' ||
    chat.errorCode === 'chat_model_invalid',
)
const showWorkspaceAction = computed(
  () => canCompose.value && workspaces.current === null,
)

const wizardVisible = ref(false)
const wizardDismissed = ref(false)
const profilesSettled = ref(false)
const needsOnboarding = computed(
  () =>
    profilesSettled.value &&
    !profiles.loading &&
    !profiles.unauthorized &&
    !profiles.error &&
    profiles.defaultProfile === null,
)
const showWizard = computed(
  () => wizardVisible.value && !wizardDismissed.value && !chat.hasMessages,
)

watch(
  () => profiles.loading,
  (loading, previous) => {
    if (previous === true && !loading) {
      profilesSettled.value = true
    }
  },
)

watch(needsOnboarding, (value) => {
  if (value) {
    wizardVisible.value = true
  }
})

function closeWizard(): void {
  wizardVisible.value = false
  wizardDismissed.value = true
}

const emptyTitle = computed(() => {
  if (profiles.loading) return '加载配置…'
  if (profiles.unauthorized) return '需要本地访问令牌'
  if (profiles.error) return '配置加载失败'
  if (!configured.value) return '还没有默认配置'
  if (!tokenPresent.value) return '需要本地访问令牌'
  if (workspaces.current === null) return '选择一个工作区开始'
  return '准备就绪'
})

const emptyDetail = computed(() => {
  if (profiles.loading) return '正在读取本机的 AI 配置。'
  if (profiles.unauthorized) return '打开配置并填写本地访问令牌，才能读取配置。'
  if (profiles.error) return profiles.error
  if (!configured.value) {
    return '先添加一份配置并设为默认；配置保存在 Patchbay 自己的数据库里。'
  }
  if (!tokenPresent.value) {
    return '在配置中粘贴本地访问令牌，或用 ?token= 打开此页。'
  }
  if (workspaces.current === null) {
    return '选一个文件夹作为对话的工作目录。首条消息后配置和工作区都会锁定。'
  }
  return '发送第一条消息开始对话；发送后 Profile、模型和推理强度会锁定。'
})

const composerPlaceholder = computed(() => {
  if (profiles.loading) return '正在加载配置…'
  if (!configured.value) return hasSession.value ? '继续这个已恢复的会话' : '先添加默认配置'
  if (!tokenPresent.value || profiles.unauthorized) return '需要本地访问令牌'
  if (workspaces.current === null) return '先选择一个工作区'
  return '输入消息，Enter 发送，Shift+Enter 换行'
})

const displayError = computed(() => {
  if (chat.error && chat.transcript.lastTurn !== 'failed') {
    return chat.error
  }
  if (profiles.error && !profiles.loading) {
    return profiles.error
  }
  return null
})
const turnError = computed(() =>
  chat.transcript.lastTurn === 'failed'
    ? chat.error ?? '本轮未能完成。'
    : null,
)

watch(
  () => profiles.defaultProfile,
  (profile) => {
    if (profile) {
      chat.configure(profile.id, profile.model_map.main, profile.effort)
    }
  },
  { immediate: true },
)

onMounted(() => {
  void profiles.load()
  void restoreActive()
})

async function restoreActive(): Promise<void> {
  if (!(await chat.restoreActive())) {
    return
  }
  if (chat.transcript.cwd !== null) {
    workspaces.choose(chat.transcript.cwd)
  }
}

async function onSend(): Promise<void> {
  if (
    !canSend.value ||
    !workspaces.current ||
    (!chat.profileId && chat.transcript.sessionId === null)
  ) {
    return
  }
  const text = composerText.value
  composerText.value = ''
  const sent = await chat.send(text, {
    profileId: chat.profileId ?? '',
    cwd: workspaces.current,
    model: chat.model,
    effort: chat.effort,
  })
  if (!sent && composerText.value === '') {
    composerText.value = text
  }
}

async function onRetry(): Promise<void> {
  await chat.retry()
}

async function onNewChat(): Promise<void> {
  await chat.newConversation()
  composerText.value = ''
  const profile = profiles.defaultProfile
  if (profile) {
    chat.configure(profile.id, profile.model_map.main, profile.effort)
  }
}

function displayDate(value: string): string {
  return value.slice(0, 10)
}

function onPickWorkspace(): void {
  if (!chat.locked) {
    workspacePickerOpen.value = true
  }
}

function onSelectModel(payload: { profileId: string; model: string }): void {
  chat.selectModel(payload.profileId, payload.model)
}

function onSelectEffort(value: EffortLevel | null): void {
  chat.selectEffort(value)
}
</script>

<template>
  <div class="ai">
    <div class="ai-body">
      <div class="tool-rail-desktop">
        <ToolRail :selected-id="selectedToolId" @select="selectedToolId = $event" />
      </div>

      <main class="chat">
        <AppTopbar
          :workspace-name="workspaces.currentName"
          :workspace-locked="chat.locked"
          :profile-name="profileName"
          :model-name="modelLabel"
          :doctor-state="doctorState"
          @pick-workspace="onPickWorkspace"
          @new-chat="onNewChat"
          @config="shell.openConfig"
        />

        <div v-if="chat.resumedFrom" class="resume-banner" role="status">
          <RotateCcw :size="15" />
          <span class="resume-title">已恢复 · {{ displayDate(chat.resumedFrom.createdAt) }} 的会话</span>
          <span class="resume-meta">
            原配置：{{ chat.resumedFrom.profileName ?? '原 Profile' }} ·
            {{ chat.resumedFrom.model ?? '未记录模型' }}
            <template v-if="chat.resumedFrom.effort">
              · {{ chat.resumedFrom.effort }}
            </template>
          </span>
        </div>

        <div v-if="showWizard" class="wizard-wrap">
          <OnboardingWizard @done="closeWizard" @skip="closeWizard" />
        </div>
        <ChatEmpty
          v-else-if="!chat.hasMessages"
          :title="emptyTitle"
          :detail="emptyDetail"
          :show-config="showConfigAction"
          :show-workspace="showWorkspaceAction"
          @config="shell.openConfig"
          @workspace="onPickWorkspace"
        />
        <MessageList
          v-else
          :items="chat.transcript.items"
          :live="chat.streaming"
          :can-retry="chat.canRetry"
          :retry-needs-new-conversation="chat.retryNeedsNewConversation"
          :turn-error="turnError"
          :show-config="showConfigAction"
          @retry="onRetry"
          @new-chat="onNewChat"
          @config="shell.openConfig"
        />

        <ChatBanner
          :message="displayError"
          :show-config="showConfigAction"
          @config="shell.openConfig"
        />

        <ComposerBar
          v-model="composerText"
          :disabled="composerDisabled"
          :workspace="workspaces.current"
          :can-send="canSend"
          :opening="chat.opening"
          :streaming="chat.streaming"
          :stopping="chat.stopping"
          :placeholder="composerPlaceholder"
          @send="onSend"
          @stop="chat.stop"
        >
          <template #meta>
            <ModelMenu
              :profiles="profiles.profiles"
              :profile-id="chat.profileId"
              :model="chat.model"
              :effort="chat.effort"
              :disabled="chat.locked || !configured"
              @select="onSelectModel"
              @effort="onSelectEffort"
            />
          </template>
        </ComposerBar>
      </main>
    </div>

    <WorkspacePicker
      :open="workspacePickerOpen"
      @close="workspacePickerOpen = false"
    />
  </div>
</template>

<style scoped>
.ai {
  display: flex;
  flex-direction: column;
  block-size: 100%;
  min-block-size: 0;
}

.ai-body {
  display: flex;
  flex: 1 1 auto;
  min-block-size: 0;
}

.tool-rail-desktop {
  display: flex;
  flex: 0 0 auto;
}

.chat {
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  min-inline-size: 0;
  min-block-size: 0;
}

.wizard-wrap {
  display: flex;
  flex: 1 1 auto;
  align-items: flex-start;
  justify-content: center;
  min-block-size: 0;
  padding: var(--sp-5) var(--sp-4);
  overflow-y: auto;
}

.resume-banner {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1) var(--sp-2);
  align-items: center;
  padding: var(--sp-2) var(--sp-4);
  border-block-end: var(--bw) solid var(--accent-border);
  background: var(--accent-bg);
  color: var(--text);
  font-size: var(--fs-sm);
}

.resume-title {
  font-weight: 600;
}

.resume-meta {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}
</style>
