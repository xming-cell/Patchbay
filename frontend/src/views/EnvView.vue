<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'

import {
  fetchEnvExport,
  fetchEnvSnapshot,
  openEnvEditor,
  openEnvPath,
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
import UiButton from '../components/ui/Button.vue'

const snapshot = ref<EnvSnapshot | null>(null)
const loading = ref(false)
const error = ref('')
const activeScope = ref('user')
const search = ref('')
const onlySecret = ref(false)
const onlyPath = ref(false)
const onlyOverridden = ref(false)
const revealed = ref<Record<string, string>>({})
const revealTimers = new Map<string, ReturnType<typeof setTimeout>>()
const revealGeneration = ref(0)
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

const machineNames = computed(() => {
  const machine = snapshot.value?.scopes.find(
    (scope) => scope.source !== 'wsl' && scope.scope === 'machine',
  )
  return new Set(machine?.variables.map((variable) => variable.name.toLowerCase()) ?? [])
})

const filteredVariables = computed(() => {
  const scope = currentScope.value
  if (!scope) {
    return []
  }
  const query = search.value.trim().toLowerCase()
  return scope.variables.filter((variable) => {
    const searchable = [
      variable.name,
      variable.value,
      variable.expanded_value,
      ...variable.entries.flatMap((entry) => [entry.raw, entry.expanded]),
    ]
    const matchesQuery =
      query === '' || searchable.some((value) => value.toLowerCase().includes(query))
    const matchesSecret = !onlySecret.value || variable.is_secret
    const matchesPath = !onlyPath.value || variable.name.toLowerCase() === 'path'
    const isUserOverride =
      scope.source !== 'wsl' &&
      scope.scope === 'user' &&
      machineNames.value.has(variable.name.toLowerCase())
    const matchesOverride = !onlyOverridden.value || isUserOverride
    return matchesQuery && matchesSecret && matchesPath && matchesOverride
  })
})

const hasFilters = computed(
  () =>
    search.value.trim() !== '' ||
    onlySecret.value ||
    onlyPath.value ||
    onlyOverridden.value,
)

function messageOf(cause: unknown): string {
  if (cause instanceof ApiError) {
    return cause.message
  }
  return cause instanceof Error ? cause.message : '请求失败'
}

function clearRevealed(): void {
  revealGeneration.value += 1
  for (const timer of revealTimers.values()) {
    clearTimeout(timer)
  }
  revealTimers.clear()
  revealed.value = {}
}

async function load(refresh = false): Promise<void> {
  if (refresh) {
    clearRevealed()
  }
  loading.value = true
  error.value = ''
  try {
    snapshot.value = await fetchEnvSnapshot(refresh)
    if (!snapshot.value.scopes.some((scope) => scopeKey(scope) === activeScope.value)) {
      const first = snapshot.value.scopes[0]
      activeScope.value = first ? scopeKey(first) : 'user'
    }
  } catch (cause) {
    error.value = messageOf(cause)
  } finally {
    loading.value = false
  }
}

function selectScope(key: string): void {
  if (activeScope.value !== key) {
    clearRevealed()
    activeScope.value = key
  }
}

function clearFilters(): void {
  search.value = ''
  onlySecret.value = false
  onlyPath.value = false
  onlyOverridden.value = false
}

function applyToken(): void {
  setLocalToken(tokenInput.value)
  tokenReady.value = getLocalToken() !== null
  tokenInput.value = ''
  void load()
}

async function toggleReveal(name: string): Promise<void> {
  const key = activeScope.value + ':' + name
  const existingTimer = revealTimers.get(key)
  if (existingTimer !== undefined) {
    clearTimeout(existingTimer)
    revealTimers.delete(key)
  }
  if (key in revealed.value) {
    const next = { ...revealed.value }
    delete next[key]
    revealed.value = next
    return
  }
  const scopeKeyAtRequest = activeScope.value
  const generationAtRequest = revealGeneration.value
  try {
    const scope = currentScope.value
    const variable = await revealEnvVariable(
      scope?.scope ?? 'user',
      name,
      scope?.source,
      scope?.distro,
    )
    if (
      activeScope.value !== scopeKeyAtRequest ||
      revealGeneration.value !== generationAtRequest
    ) {
      return
    }
    revealed.value = { ...revealed.value, [key]: variable.value }
    revealTimers.set(
      key,
      setTimeout(() => {
        const next = { ...revealed.value }
        delete next[key]
        revealed.value = next
        revealTimers.delete(key)
      }, 60_000),
    )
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

async function openPath(path: string): Promise<void> {
  const scope = currentScope.value
  if (!scope) {
    return
  }
  try {
    const result = await openEnvPath(path, scope.source ?? 'windows', scope.distro ?? '')
    editorMessage.value = result.message
  } catch (cause) {
    error.value = messageOf(cause)
  }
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

onUnmounted(() => {
  clearRevealed()
  if (copiedTimer.value !== null) {
    clearTimeout(copiedTimer.value)
  }
})
</script>

<template>
  <main class="env">
    <PageHeader
      title="环境变量"
      badge="只读"
      lead="查看 Windows 与 WSL 环境变量；修改请使用系统设置。"
    >
      <template #actions>
        <UiButton
          variant="primary"
          class="env-primary-action"
          data-testid="open-editor"
          @click="openEditor"
        >
          打开系统设置
        </UiButton>
        <UiButton
          variant="ghost"
          data-testid="open-tutorial"
          @click="openTutorial"
        >
          教程
        </UiButton>
        <UiButton
          variant="ghost"
          data-testid="export-env"
          :disabled="snapshot === null || loading"
          @click="exportJson"
        >
          导出 JSON
        </UiButton>
        <UiButton
          variant="ghost"
          data-testid="refresh-env"
          :disabled="loading"
          @click="load(true)"
        >
          {{ loading ? '刷新中…' : '刷新' }}
        </UiButton>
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
        <UiButton variant="primary" @click="applyToken">连接</UiButton>
      </div>
      <p class="hint">也可以用 <code>?token=&lt;令牌&gt;</code> 打开本页。</p>
    </section>

    <PageState
      v-if="loading && snapshot === null"
      state="loading"
      :loading-rows="6"
      test-id="env-skeleton"
    />
    <PageState v-if="error" state="error" :message="error" test-id="env-error">
      <template #action>
        <UiButton variant="ghost" :disabled="loading" @click="load(false)">重试</UiButton>
      </template>
    </PageState>
    <p v-if="editorMessage" class="hint" data-testid="editor-message">{{ editorMessage }}</p>

    <template v-if="snapshot !== null">
      <section v-if="!snapshot.supported" class="unsupported" data-testid="unsupported">
        <p>
          当前平台（{{ snapshot.platform }}）没有 Windows 注册表。此页只在 Windows 上读取真实环境变量。
        </p>
        <p class="hint">你仍然可以查看教程，在对应系统里手动设置。</p>
        <UiButton variant="ghost" @click="openTutorial">查看教程</UiButton>
      </section>

      <template v-else>
        <section class="toolbar-card" aria-label="环境变量筛选">
          <div class="scope-switch" role="group" aria-label="环境变量范围">
            <button
              v-for="scope in snapshot.scopes"
              :key="scopeKey(scope)"
              type="button"
              data-testid="scope-tab"
              :aria-pressed="activeScope === scopeKey(scope)"
              :class="{ active: activeScope === scopeKey(scope) }"
              @click="selectScope(scopeKey(scope))"
            >
              {{
                scope.source === 'wsl'
                  ? 'WSL: ' + (scope.distro || '未知发行版')
                  : scope.scope === 'user'
                    ? '用户'
                    : '系统'
              }}
              <span>{{ scope.variables.length }}</span>
            </button>
          </div>
          <label class="search-box">
            <span class="visually-hidden">搜索变量名称和值</span>
            <input
              v-model="search"
              data-testid="env-search"
              type="search"
              placeholder="搜索名称、值或展开路径"
              autocomplete="off"
            />
          </label>
          <div class="filters" role="group" aria-label="变量筛选">
            <button
              type="button"
              data-testid="env-filter-secret"
              :aria-pressed="onlySecret"
              :class="{ active: onlySecret }"
              @click="onlySecret = !onlySecret"
            >
              仅密钥
            </button>
            <button
              type="button"
              data-testid="env-filter-path"
              :aria-pressed="onlyPath"
              :class="{ active: onlyPath }"
              @click="onlyPath = !onlyPath"
            >
              仅路径
            </button>
            <button
              type="button"
              data-testid="env-filter-overridden"
              :aria-pressed="onlyOverridden"
              :class="{ active: onlyOverridden }"
              @click="onlyOverridden = !onlyOverridden"
            >
              用户覆盖
            </button>
          </div>
          <p class="result-count" data-testid="env-result-count" aria-live="polite">
            {{ filteredVariables.length }} 个结果
          </p>
        </section>

        <p class="hint secret-hint">
          密钥默认打码；点显示后才会从本机读取明文，60 秒后自动隐藏。导出永远打码。
        </p>

        <PageState
          v-if="currentScope && filteredVariables.length === 0"
          :state="currentScope.variables.length === 0 ? 'empty' : 'no-match'"
          :message="currentScope.variables.length === 0 ? '此范围没有环境变量。' : '没有匹配的变量。'"
          :test-id="currentScope.variables.length === 0 ? 'env-empty' : 'env-no-match'"
        >
          <template v-if="hasFilters" #action>
            <UiButton variant="ghost" @click="clearFilters">清除筛选</UiButton>
          </template>
        </PageState>
        <EnvScopePanel
          v-else-if="currentScope"
          :scope="currentScope"
          :scope-key="activeScope"
          :variables="filteredVariables"
          :revealed="revealed"
          :copied-name="copiedName"
          @reveal="toggleReveal"
          @copy="copyValue"
          @open-path="openPath"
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
  box-sizing: border-box;
  display: flex;
  inline-size: 100%;
  min-inline-size: 0;
  block-size: 100%;
  flex-direction: column;
  gap: var(--sp-4);
  margin: 0 auto;
  padding: var(--sp-5);
  overflow: hidden;
  text-align: left;
}

.env :deep(.env-primary-action) {
  background: var(--text);
  color: var(--bg);
}

.toolbar-card {
  display: grid;
  grid-template-columns: minmax(0, auto) minmax(12rem, 1fr);
  gap: var(--sp-3);
  align-items: center;
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface);
}

.scope-switch,
.filters {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1);
  align-items: center;
}

.scope-switch {
  padding: var(--sp-1);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
}

.scope-switch button,
.filters button {
  min-block-size: var(--control-h);
  padding-inline: var(--sp-2);
  border: var(--bw) solid transparent;
  border-radius: var(--r-sm);
  background: transparent;
  color: var(--text);
  font: inherit;
  font-size: var(--fs-sm);
  white-space: nowrap;
}

.scope-switch button.active,
.filters button.active {
  border-color: var(--accent-border);
  background: var(--accent-bg);
  color: var(--text-h);
}

.scope-switch span {
  margin-inline-start: var(--sp-1);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.search-box {
  min-inline-size: 0;
}

.search-box input {
  inline-size: 100%;
  min-block-size: var(--control-h);
  padding-inline: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  color: var(--text);
  font: inherit;
}

.filters {
  grid-column: 1 / -1;
}

.filters button {
  border-color: var(--border);
  border-radius: var(--r-pill);
  background: var(--surface-2);
}

.result-count {
  grid-column: 1 / -1;
  margin: 0;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.hint,
.source-warning {
  margin: 0;
  color: var(--text-dim);
  font-size: var(--fs-sm);
  line-height: 1.5;
}

.secret-hint {
  margin-block: calc(-1 * var(--sp-2)) 0;
}

.source-warning {
  padding: var(--sp-2) var(--sp-3);
  border-inline-start: calc(var(--bw) * 3) solid var(--accent-border);
  background: var(--surface-2);
}

.auth,
.unsupported {
  padding: var(--sp-4);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface);
}

.auth-row {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
}

.auth-row input {
  flex: 1 1 16rem;
  min-block-size: var(--control-h);
  padding-inline: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  color: var(--text);
  font: inherit;
}

.visually-hidden {
  position: absolute;
  inline-size: var(--bw);
  block-size: var(--bw);
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

@media (min-width: 56rem) {
  .filters,
  .result-count {
    grid-column: auto;
  }
}

@media (max-width: 48rem) {
  .env {
    padding: var(--sp-3);
  }

  .toolbar-card {
    grid-template-columns: minmax(0, 1fr);
  }

  .result-count {
    grid-column: auto;
  }
}
</style>
