<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import {
  fetchEnvExport,
  fetchEnvSnapshot,
  openEnvEditor,
  revealEnvVariable,
  type EnvScope,
  type EnvSnapshot,
} from '../api/env'
import { ApiError } from '../api/client'
import { getLocalToken, setLocalToken } from '../api/profiles'
import EnvScopePanel from '../components/env/EnvScopePanel.vue'
import TutorialDialog from '../components/env/TutorialDialog.vue'
import PageHeader from '../components/ui/PageHeader.vue'
import PageState from '../components/ui/PageState.vue'


const snapshot = ref<EnvSnapshot | null>(null)
const loading = ref(false)
const error = ref('')
const activeScope = ref('user')
const search = ref('')
const revealed = ref<Record<string, string>>({})
const copiedName = ref<string | null>(null)
const copiedTimer = ref<ReturnType<typeof setTimeout> | null>(null)
const tutorialOpen = ref(false)
const tutorialMessage = ref('')
const editorMessage = ref('')
const tokenReady = ref(getLocalToken() !== null)
const tokenInput = ref('')

function scopeKey(scope: EnvScope): string {
  if (scope.source === 'wsl') {
    return 'wsl:' + (scope.distro || 'unknown') + ':' + scope.scope
  }
  return scope.scope
}

const currentScope = computed(() => {
  if (snapshot.value === null) {
    return null
  }
  return snapshot.value.scopes.find((scope) => scopeKey(scope) === activeScope.value) ?? null
})

function messageOf(cause: unknown): string {
  if (cause instanceof ApiError) {
    return cause.message
  }
  return cause instanceof Error ? cause.message : '请求失败'
}

async function load(refresh = false): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    snapshot.value = await fetchEnvSnapshot(refresh)
    const first = snapshot.value.scopes[0]
    if (first) {
      activeScope.value = scopeKey(first)
    }
  } catch (cause) {
    error.value = messageOf(cause)
  } finally {
    loading.value = false
  }
}

function applyToken(): void {
  setLocalToken(tokenInput.value)
  tokenReady.value = getLocalToken() !== null
  tokenInput.value = ''
  void load()
}

async function toggleReveal(name: string): Promise<void> {
  const key = activeScope.value + ':' + name
  if (key in revealed.value) {
    const next = { ...revealed.value }
    delete next[key]
    revealed.value = next
    return
  }
  try {
    const scope = currentScope.value
    const variable = await revealEnvVariable(
      scope?.scope ?? 'user',
      name,
      scope?.source,
      scope?.distro,
    )
    revealed.value = { ...revealed.value, [key]: variable.value }
  } catch (cause) {
    error.value = messageOf(cause)
  }
}

async function copyValue(value: string, name: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(value)
    copiedName.value = name
    if (copiedTimer.value !== null) {
      clearTimeout(copiedTimer.value)
    }
    copiedTimer.value = setTimeout(() => {
      copiedName.value = null
    }, 1500)
  } catch {
    error.value = '复制失败，请手动选择文本。'
  }
}

async function openEditor(): Promise<void> {
  editorMessage.value = ''
  try {
    const result = await openEnvEditor()
    if (result.opened) {
      editorMessage.value = '已打开 Windows 环境变量对话框。'
      return
    }
    tutorialMessage.value = result.message
    tutorialOpen.value = true
  } catch (cause) {
    tutorialMessage.value = messageOf(cause)
    tutorialOpen.value = true
  }
}

function openTutorial(): void {
  tutorialMessage.value = ''
  tutorialOpen.value = true
}

async function exportJson(): Promise<void> {
  try {
    const payload = await fetchEnvExport()
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'patchbay-env-' + payload.exported_at.slice(0, 10) + '.json'
    link.click()
    URL.revokeObjectURL(url)
    editorMessage.value = '已导出打码后的 JSON（不含明文密钥）。'
  } catch (cause) {
    error.value = messageOf(cause)
  }
}

onMounted(() => {
  if (tokenReady.value) {
    void load()
  }
})
</script>

<template>
  <main class="env">
    <PageHeader
      title="环境变量（只读）"
      badge="只读"
      lead="本页不修改系统；修改在 Windows 对话框里完成。"
    >
      <template #actions>
        <button type="button" data-testid="open-editor" @click="openEditor">
          打开 Windows 环境变量
        </button>
        <button type="button" data-testid="open-tutorial" @click="openTutorial">教程</button>
        <button
          type="button"
          data-testid="export-env"
          :disabled="snapshot === null || loading"
          @click="exportJson"
        >
          导出 JSON
        </button>
      </template>
    </PageHeader>

    <p
      v-for="warning in snapshot?.warnings ?? []"
      :key="warning"
      class="source-warning"
      role="status"
      data-testid="env-source-warning"
    >
      {{ warning }}
    </p>

    <section v-if="!tokenReady" class="auth" data-testid="auth-panel">
      <p>本地 API 需要 <code>runtime.json</code> 里的访问令牌；粘贴后只保存在内存。</p>
      <div class="auth-row">
        <input
          v-model="tokenInput"
          data-testid="local-token"
          type="password"
          placeholder="本地访问令牌"
          autocomplete="off"
        />
        <button type="button" @click="applyToken">连接</button>
      </div>
      <p class="hint">也可以用 <code>?token=&lt;令牌&gt;</code> 打开本页。</p>
    </section>

    <PageState
      v-if="loading && snapshot === null"
      state="loading"
      :loading-rows="6"
      test-id="env-skeleton"
    />
    <PageState
      v-if="error"
      state="error"
      :message="error"
      test-id="env-error"
    >
      <template #action>
        <button type="button" :disabled="loading" @click="load(false)">重试</button>
      </template>
    </PageState>
    <p v-if="editorMessage" class="hint" data-testid="editor-message">{{ editorMessage }}</p>

    <template v-if="snapshot !== null">
      <section v-if="!snapshot.supported" class="unsupported" data-testid="unsupported">
        <p>
          当前平台（{{ snapshot.platform }}）没有 Windows 注册表。此页只在 Windows 上读取真实环境变量。
        </p>
        <p class="hint">你仍然可以查看教程，在对应系统里手动设置。</p>
        <button type="button" @click="openTutorial">查看教程</button>
      </section>

      <template v-else>
        <div class="toolbar">
          <div class="tabs" role="tablist" aria-label="环境变量范围">
            <button
              v-for="scope in snapshot.scopes"
              :key="scopeKey(scope)"
              type="button"
              role="tab"
              data-testid="scope-tab"
              :aria-selected="activeScope === scopeKey(scope)"
              :class="{ active: activeScope === scopeKey(scope) }"
              @click="activeScope = scopeKey(scope)"
            >
              {{
                scope.source === 'wsl'
                  ? 'WSL: ' + (scope.distro || '未知发行版')
                  : scope.scope === 'user'
                    ? '用户变量'
                    : '系统变量'
              }}
              （{{ scope.variables.length }}）
            </button>
          </div>
          <input
            v-model="search"
            data-testid="env-search"
            type="search"
            placeholder="按名称筛选"
            autocomplete="off"
          />
        </div>

        <p class="hint">
          密钥默认打码；点「显示」才会向本机 API 取一次明文。导出永远打码。
        </p>

        <EnvScopePanel
          v-if="currentScope"
          :scope="currentScope"
          :scope-key="activeScope"
          :search="search"
          :revealed="revealed"
          :copied-name="copiedName"
          @reveal="toggleReveal"
          @copy="copyValue"
        />
      </template>
    </template>

    <TutorialDialog
      :open="tutorialOpen"
      :message="tutorialMessage"
      @close="tutorialOpen = false"
    />
  </main>
</template>

<style scoped>
.env {
  max-width: 64rem;
  margin: 0 auto;
  padding: 1.5rem;
  text-align: left;
}

.page-head {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  align-items: flex-end;
  justify-content: space-between;
  margin-bottom: 1.5rem;
}

.page-head h1 {
  margin: 0 0 0.5rem;
  font-size: 1.75rem;
  letter-spacing: 0;
}

.lead,
.hint,
.empty {
  color: var(--text);
  font-size: 0.875rem;
  line-height: 1.6;
}

.hint {
  margin: 0.75rem 0;
}

.error {
  margin: 0.75rem 0;
  padding: 0.5rem 0.75rem;
  border-inline-start: 0.18rem solid var(--accent);
  background: var(--accent-bg);
}

.head-actions,
.auth-row,
.toolbar,
.tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}

.toolbar {
  justify-content: space-between;
  margin-top: 1rem;
}

.tabs button {
  padding: 0.35rem 0.7rem;
  border: thin solid var(--border);
  border-radius: var(--r-pill);
  background: transparent;
  color: var(--text);
}

.tabs button.active {
  border-color: var(--accent-border);
  background: var(--accent-bg);
  color: var(--text-h);
}

.toolbar input {
  flex: 1 1 14rem;
  max-width: 22rem;
  padding: 0.4rem 0.5rem;
  border: thin solid var(--border);
  border-radius: 0.35rem;
  background: var(--bg);
  color: var(--text-h);
  font: inherit;
}

.auth,
.unsupported {
  margin: 1rem 0;
  padding: 1rem;
  border: thin solid var(--border);
  border-radius: 0.5rem;
  background: var(--code-bg);
}

.auth-row input {
  flex: 1 1 16rem;
  padding: 0.4rem 0.5rem;
  border: thin solid var(--border);
  border-radius: 0.35rem;
  background: var(--bg);
  color: var(--text-h);
  font: inherit;
}
</style>
