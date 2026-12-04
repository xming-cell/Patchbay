<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ArrowUp, Paperclip } from 'lucide-vue-next'
import AppTopbar from '../components/shell/AppTopbar.vue'
import ToolLogo from '../components/shell/ToolLogo.vue'
import ToolRail from '../components/shell/ToolRail.vue'
import Button from '../components/ui/Button.vue'
import { defaultTool, tools } from '../modules/tools'
import { useProfilesStore } from '../stores/profiles'
import { useShellStore } from '../stores/shell'

const profiles = useProfilesStore()
const shell = useShellStore()
const selectedToolId = ref(defaultTool.id)

const isConfigured = computed(() => profiles.defaultProfile !== null)
const selectedTool = computed(
  () => tools.find((tool) => tool.id === selectedToolId.value) ?? defaultTool,
)
const modelLabel = computed(
  () => profiles.defaultProfile?.model_map.main || '未选择模型',
)
const effortLabel = computed(() => profiles.defaultProfile?.effort ?? '默认')

const emptyTitle = computed(() => {
  if (profiles.loading) return '加载配置…'
  if (profiles.unauthorized) return '需要本地访问令牌'
  if (profiles.error) return '配置加载失败'
  if (!isConfigured.value) return '还没有默认配置'
  return '对话后端尚未接入'
})

const emptyDetail = computed(() => {
  if (profiles.loading) return '正在读取本机的 AI 配置。'
  if (profiles.unauthorized) return '打开配置并填写本地访问令牌，才能读取配置。'
  if (profiles.error) return profiles.error
  if (!isConfigured.value) return '先添加一份配置并设为默认；配置保存在 Patchbay 自己的数据库里。'
  return '006 只交付工作台骨架；007 接入 SDK 后，这里会显示消息流。'
})

onMounted(() => {
  void profiles.load()
})
</script>

<template>
  <div class="ai">
    <div class="ai-body">
      <div class="tool-rail-desktop">
        <ToolRail :selected-id="selectedToolId" @select="selectedToolId = $event" />
      </div>

      <main class="chat">
        <AppTopbar />
        <div class="chat-toolbar">
          <label class="tool-select-label" for="tool-select">工具</label>
          <select id="tool-select" v-model="selectedToolId" class="tool-select">
            <option v-for="tool in tools" :key="tool.id" :value="tool.id">
              {{ tool.name }}
            </option>
          </select>
        </div>

        <section class="chat-empty" aria-live="polite">
          <div class="empty-mark">
            <ToolLogo :tool="selectedTool" size="lg" />
          </div>
          <h1>{{ emptyTitle }}</h1>
          <p class="empty-detail">{{ emptyDetail }}</p>
          <Button variant="ghost" @click="shell.openConfig">打开配置</Button>
        </section>

        <form class="composer" aria-label="消息输入" @submit.prevent>
          <textarea
            class="composer-input"
            rows="2"
            disabled
            aria-label="消息输入（尚未接入）"
            placeholder="对话后端尚未接入；007 起可用"
          />
          <div class="composer-bar">
            <Button variant="ghost" disabled title="文件引用尚未接入">
              <Paperclip :size="16" />
              <span>@文件</span>
            </Button>
            <span class="composer-spacer" />
            <span class="meta-pill" :title="modelLabel">{{ modelLabel }}</span>
            <span class="meta-pill">Effort: {{ effortLabel }}</span>
            <Button
              size="icon"
              variant="primary"
              disabled
              title="发送尚未接入"
              aria-label="发送"
            >
              <ArrowUp :size="16" />
            </Button>
          </div>
        </form>
      </main>
    </div>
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

.chat-toolbar {
  display: none;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-2) var(--sp-4);
  border-block-end: var(--bw) solid var(--border);
}

.tool-select-label {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.tool-select {
  block-size: var(--control-h);
  padding-inline: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  background: var(--surface-2);
  color: var(--text);
  font-size: var(--fs-sm);
}

.chat-empty {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--sp-3);
  min-block-size: 0;
  overflow: auto;
  padding: var(--sp-6) var(--sp-5);
  text-align: center;
}

.empty-mark {
  display: grid;
  place-items: center;
  inline-size: var(--sp-7);
  block-size: var(--sp-7);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface-2);
}

.chat-empty h1 {
  font-size: var(--fs-xl);
  line-height: 1.3;
}

.empty-detail {
  max-inline-size: 34rem;
  color: var(--text-dim);
  line-height: 1.6;
}

.composer {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  flex: 0 0 auto;
  min-block-size: var(--composer-min-h);
  margin: 0 var(--sp-4) var(--sp-4);
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface);
}

.composer-input {
  inline-size: 100%;
  min-block-size: var(--sp-6);
  padding: var(--sp-1) 0;
  border: 0;
  resize: none;
  background: transparent;
  color: var(--text);
  line-height: 1.5;
}

.composer-input:disabled {
  color: var(--text-dim);
  cursor: not-allowed;
}

.composer-bar {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
}

.composer-spacer {
  flex: 1 1 auto;
}

.meta-pill {
  overflow: hidden;
  max-inline-size: 14rem;
  padding: var(--sp-1) var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-pill);
  color: var(--text-dim);
  font-size: var(--fs-xs);
  text-overflow: ellipsis;
  white-space: nowrap;
}

@media (max-width: 56.25rem) {
  .tool-rail-desktop {
    display: none;
  }

  .chat-toolbar {
    display: flex;
  }
}
</style>
