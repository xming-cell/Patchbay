<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { ApiError } from '../api/client'
import { fetchToolConfig, type ToolConfigSnapshot } from '../api/toolConfig'
import ToolConfigTable from '../components/toolconfig/ToolConfigTable.vue'
import PageHeader from '../components/ui/PageHeader.vue'
import PageState from '../components/ui/PageState.vue'

const snapshot = ref<ToolConfigSnapshot | null>(null)
const activeToolId = ref('')
const loading = ref(false)
const error = ref('')
const copyError = ref('')
const copiedKey = ref<string | null>(null)
const refreshedAt = ref('')

const tools = computed(() => snapshot.value?.tools ?? [])

const activeTool = computed(
  () => tools.value.find((tool) => tool.id === activeToolId.value) ?? tools.value[0] ?? null,
)

const sources = computed(() => activeTool.value?.sources ?? [])

const allFailed = computed(
  () => sources.value.length > 0 && sources.value.every((source) => source.state === 'error'),
)

function messageOf(cause: unknown): string {
  if (cause instanceof ApiError) {
    return cause.message
  }
  return cause instanceof Error ? cause.message : '请求失败'
}

function formatTime(value: string): string {
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? ''
    : date.toLocaleTimeString('zh-CN', { hour12: false })
}

async function load(): Promise<void> {
  if (loading.value) {
    return
  }
  loading.value = true
  error.value = ''
  try {
    const data = await fetchToolConfig()
    snapshot.value = data
    refreshedAt.value = formatTime(data.generated_at)
    if (!data.tools.some((tool) => tool.id === activeToolId.value)) {
      activeToolId.value = data.tools[0]?.id ?? ''
    }
  } catch (cause) {
    error.value = messageOf(cause)
  } finally {
    loading.value = false
  }
}

async function copy(value: string, key: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(value)
    copiedKey.value = key
    copyError.value = ''
    window.setTimeout(() => {
      if (copiedKey.value === key) {
        copiedKey.value = null
      }
    }, 1500)
  } catch {
    copyError.value = '复制失败，请检查剪贴板权限后重试。'
  }
}

onMounted(() => {
  void load()
})
</script>

<template>
  <main class="tool-config">
    <PageHeader
      title="工具配置"
      badge="只读"
      lead="查看各工具在本机与项目里的配置文件；本页不写入、不生成、不同步任何配置。"
    >
      <template #actions>
        <span v-if="refreshedAt" data-testid="tool-config-refreshed-at">上次刷新 {{ refreshedAt }}</span>
        <button
          type="button"
          data-testid="refresh-tool-config"
          :disabled="loading"
          @click="load()"
        >
          {{ loading ? '刷新中…' : '刷新' }}
        </button>
      </template>
    </PageHeader>

    <PageState
      v-if="error"
      state="error"
      :message="error"
      test-id="tool-config-error"
    >
      <template #action>
        <button type="button" :disabled="loading" @click="load()">重试</button>
      </template>
    </PageState>

    <PageState
      v-else-if="allFailed"
      state="error"
      message="所有配置来源都没有读到，可能是权限或路径问题；详情见每一行的展开内容。"
      test-id="tool-config-degraded"
    >
      <template #action>
        <button type="button" :disabled="loading" @click="load()">重试</button>
      </template>
    </PageState>

    <p v-if="copyError" class="banner copy-error" role="alert" data-testid="tool-config-copy-error">
      {{ copyError }}
    </p>

    <PageState
      v-if="loading && snapshot === null"
      state="loading"
      :loading-rows="4"
      test-id="tool-config-skeleton"
    />

    <template v-else-if="snapshot !== null">
      <nav v-if="tools.length > 0" class="tool-tabs" role="tablist" aria-label="工具">
        <button
          v-for="tool in tools"
          :key="tool.id"
          type="button"
          role="tab"
          :aria-selected="activeTool?.id === tool.id"
          :data-testid="'tool-' + tool.id"
          :class="{ active: activeTool?.id === tool.id }"
          @click="activeToolId = tool.id"
        >
          {{ tool.name }}
        </button>
      </nav>

      <PageState
        v-if="sources.length === 0"
        state="empty"
        message="这个工具还没有可读的配置来源"
        test-id="tool-config-empty"
      />
      <ToolConfigTable
        v-else
        :sources="sources"
        :copied-key="copiedKey"
        @copy="copy"
      />
    </template>
  </main>
</template>

<style scoped>
.tool-config {
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
  inline-size: 100%;
  min-inline-size: 0;
  block-size: 100%;
  padding: var(--sp-5);
  overflow: hidden;
}

.page-head,
.head-actions,
.title-row {
  display: flex;
  align-items: center;
}

.page-head {
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--sp-3);
}

.title-row {
  gap: var(--sp-3);
}

h1 {
  margin: 0;
  font-size: var(--fs-xl);
}

.lead {
  margin: var(--sp-1) 0 0;
  color: var(--text-dim);
  font-size: var(--fs-sm);
}

.readonly-badge {
  padding-inline: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-pill);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.head-actions {
  gap: var(--sp-3);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.head-actions button,
.banner button {
  min-block-size: var(--control-h);
  padding-inline: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
  color: var(--text);
}

.head-actions button:disabled,
.banner button:disabled {
  opacity: 0.55;
}

.tool-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
}

.tool-tabs button {
  min-block-size: var(--control-h);
  padding-inline: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-pill);
  background: transparent;
  color: var(--text-dim);
}

.tool-tabs button.active {
  border-color: var(--accent-border);
  background: var(--accent-bg);
  color: var(--text-h);
}

.banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-3);
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
}

.banner.error,
.banner.degraded {
  box-shadow: inset calc(var(--bw) * 3) 0 0 var(--danger);
}

.banner.degraded {
  background: var(--danger-bg);
}

.banner.copy-error {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.empty {
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
}

.empty p {
  margin: 0;
}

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

.skeleton div {
  block-size: var(--row-h);
  border-radius: var(--r-md);
  background: var(--surface-2);
}
</style>
