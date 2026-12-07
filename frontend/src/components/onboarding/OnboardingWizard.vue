<script setup lang="ts">
import { computed, ref } from 'vue'

import ProfileForm from '../config/ProfileForm.vue'
import type { Profile } from '../../api/profiles'
import { useProfilesStore } from '../../stores/profiles'

const emit = defineEmits<{ done: []; skip: [] }>()

const store = useProfilesStore()

type Step = 'pick' | 'credential' | 'test'

const step = ref<Step>('pick')
const target = ref<Profile | null>(null)
const selectedIds = ref<string[]>([])
const note = ref('')
const error = ref('')
const showManualForm = ref(false)

const steps = [
  { id: 'pick', label: '选配置' },
  { id: 'credential', label: '补凭据' },
  { id: 'test', label: '测试连接' },
] as const

const stepNumber = computed(() => (step.value === 'pick' ? 1 : step.value === 'credential' ? 2 : 3))

function needsCredential(profile: Profile): boolean {
  return profile.has_secret === false && profile.auth_kind !== 'none'
}

function advance(profile: Profile): void {
  target.value = profile
  step.value = needsCredential(profile) ? 'credential' : 'test'
}

async function useProfile(profile: Profile): Promise<void> {
  error.value = ''
  target.value = profile
  if (profile.is_default) {
    advance(profile)
    return
  }
  const made = await store.setDefault(profile.id)
  if (made === null) {
    error.value = store.error ?? '设为默认失败，请重试'
    return
  }
  advance(made)
}

function openManual(): void {
  note.value = ''
  showManualForm.value = true
}

function manualFromImport(): void {
  closeImport()
  openManual()
}

function onManualSaved(profile: Profile): void {
  void useProfile(profile)
}

function onCredentialSaved(profile: Profile): void {
  target.value = profile
  step.value = 'test'
}

async function openImport(): Promise<void> {
  error.value = ''
  note.value = ''
  selectedIds.value = []
  await store.loadPreview()
  if (store.error !== null && store.preview === null) {
    error.value = store.error
  }
}

function closeImport(): void {
  selectedIds.value = []
  note.value = ''
  store.closePreview()
}

async function doImport(): Promise<void> {
  error.value = ''
  const result = await store.importSelected(
    selectedIds.value.map((source_id) => ({ source_id })),
  )
  if (result === null) {
    error.value = store.error ?? '导入失败'
    return
  }
  note.value = '已导入 ' + result.created.length + ' 份'
  selectedIds.value = []
  if (result.created.length === 0) {
    return
  }
  const chosen = result.created.find((profile) => profile.is_default) ?? result.created[0]
  if (chosen === undefined) {
    return
  }
  await useProfile(chosen)
}

const report = computed(() => (target.value === null ? undefined : store.reports[target.value.id]))
const testing = computed(() => (target.value === null ? false : store.running[target.value.id] === true))
const statusLabel: Record<string, string> = {
  pass: '通过',
  fail: '失败',
}

function runTest(): void {
  if (target.value !== null) {
    void store.runTest(target.value.id)
  }
}

function finish(): void {
  emit('done')
}
</script>

<template>
  <section class="wizard" data-testid="onboarding-wizard" aria-label="首跑向导">
    <header class="wizard-head">
      <h2>先配好一份 AI 配置</h2>
      <button type="button" class="skip" data-testid="wizard-skip" @click="emit('skip')">跳过</button>
    </header>
    <p class="hint">三步：选一份配置、补上凭据、测试连接。配置和凭据只保存在 Patchbay 自己的数据库里。</p>

    <ol class="steps">
      <li
        v-for="(item, index) in steps"
        :key="item.id"
        :class="{ current: stepNumber === index + 1, done: stepNumber > index + 1 }"
      >
        <span class="step-no">{{ index + 1 }}</span>
        {{ item.label }}
      </li>
    </ol>

    <p v-if="error" class="error" role="alert" data-testid="wizard-error">{{ error }}</p>
    <p v-if="note" class="hint" data-testid="wizard-note">{{ note }}</p>

    <div v-if="step === 'pick'" class="panel" data-testid="wizard-pick">
      <div v-if="target !== null" class="row">
        <span>{{ target.name }} 已建好，但还没设为默认。</span>
        <button type="button" data-testid="wizard-retry-default" @click="useProfile(target)">
          重试设为默认
        </button>
      </div>

      <div v-if="store.preview === null" class="row">
        <button type="button" data-testid="wizard-import" :disabled="store.previewing" @click="openImport">
          从 CC Switch 导入
        </button>
        <button type="button" data-testid="wizard-manual" @click="openManual">手动新建</button>
      </div>

      <div v-if="store.preview === null && store.error && !error" class="hint">
        {{ store.error }}
      </div>

      <div v-if="store.preview !== null" data-testid="wizard-import-panel">
        <p class="hint">{{ store.preview.db_path }}</p>
        <p v-if="store.preview.warnings.length > 0" class="hint">
          {{ store.preview.warnings.join('；') }}
        </p>
        <p v-if="store.preview.candidates.length === 0" class="hint" data-testid="wizard-import-empty">
          没有可导入的 Claude provider，可以手动新建。
        </p>
        <div v-if="store.preview.candidates.length === 0" class="row">
          <button type="button" data-testid="wizard-manual-fallback" @click="manualFromImport">
            手动新建
          </button>
        </div>
        <label
          v-for="candidate in store.preview.candidates"
          :key="candidate.source_id"
          class="candidate"
          :class="{ disabled: candidate.already_imported }"
        >
          <input
            v-model="selectedIds"
            type="checkbox"
            :value="candidate.source_id"
            :disabled="candidate.already_imported"
          />
          <span>{{ candidate.name }}</span>
          <span class="badge">{{ candidate.auth_kinds.join(' / ') }}</span>
          <span v-if="candidate.already_imported" class="badge">已导入</span>
        </label>
        <div class="row">
          <button
            type="button"
            data-testid="wizard-import-selected"
            :disabled="selectedIds.length === 0 || store.importing"
            @click="doImport"
          >
            导入所选（{{ selectedIds.length }}）
          </button>
          <button type="button" data-testid="wizard-import-cancel" @click="closeImport">取消</button>
        </div>
      </div>

      <div v-if="showManualForm" class="manual">
        <ProfileForm
          key="wizard-create"
          validate
          force-default
          inline-error
          submit-label="创建并继续"
          @saved="onManualSaved"
          @cancel="showManualForm = false"
        />
      </div>
    </div>

    <div v-else-if="step === 'credential' && target !== null" class="panel" data-testid="wizard-credential">
      <p class="hint">这份配置还没有凭据。填上后继续；也可以先跳过，稍后在配置里补。</p>
      <ProfileForm
        :key="'credential-' + target.id"
        :profile="target"
        validate
        inline-error
        submit-label="保存并继续"
        :allow-cancel="false"
        @saved="onCredentialSaved"
      />
      <div class="row">
        <button type="button" data-testid="wizard-credential-skip" @click="step = 'test'">
          先跳过
        </button>
      </div>
    </div>

    <div v-else-if="step === 'test' && target !== null" class="panel" data-testid="wizard-test">
      <dl class="summary">
        <div>
          <dt>配置</dt>
          <dd>{{ target.name }}</dd>
        </div>
        <div>
          <dt>Base URL</dt>
          <dd>{{ target.base_url ?? '未填' }}</dd>
        </div>
        <div>
          <dt>凭据</dt>
          <dd>{{ target.has_secret ? '已保存' : '未保存' }}</dd>
        </div>
      </dl>
      <div class="row">
        <button
          type="button"
          data-testid="wizard-run-test"
          :disabled="testing"
          @click="runTest"
        >
          {{ testing ? '测试中…' : '测试连接' }}
        </button>
        <button type="button" data-testid="wizard-finish" @click="finish">完成</button>
      </div>
      <p class="hint">这里只显示探测结果，不拦着你继续；随时可以再来一次。</p>
      <div v-if="report" class="report" data-testid="wizard-report">
        <p v-if="report.error" class="error">{{ report.error.message }}</p>
        <ul class="checks">
          <li v-for="check in report.checks" :key="check.name" class="check" data-testid="wizard-check">
            <span>{{ check.name }}</span>
            <span class="badge">{{ statusLabel[check.status] ?? check.status }}</span>
            <span v-if="check.latency_ms !== null && check.latency_ms !== undefined" class="latency">
              {{ check.latency_ms }} ms
            </span>
            <span v-if="check.detail" class="detail">{{ check.detail }}</span>
          </li>
        </ul>
      </div>
    </div>
  </section>
</template>

<style scoped>
.wizard {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  inline-size: 100%;
  max-inline-size: 40rem;
  margin: 0 auto;
  padding: var(--sp-4);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface);
  text-align: start;
}

.wizard-head {
  display: flex;
  gap: var(--sp-2);
  align-items: center;
  justify-content: space-between;
}

h2 {
  font-size: var(--fs-lg);
  font-weight: 600;
}

.hint {
  color: var(--text-dim);
  font-size: var(--fs-sm);
}

.error {
  padding: var(--sp-2) var(--sp-3);
  border-inline-start: var(--bw) solid var(--danger);
  border-radius: var(--r-sm);
  background: var(--accent-bg);
  font-size: var(--fs-sm);
}

.steps {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  margin: 0;
  padding: 0;
  list-style: none;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.steps li {
  display: flex;
  gap: var(--sp-1);
  align-items: center;
}

.steps li.current {
  color: var(--text);
}

.steps li.done {
  color: var(--accent);
}

.step-no {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  inline-size: var(--sp-5);
  block-size: var(--sp-5);
  border: var(--bw) solid currentColor;
  border-radius: var(--r-pill);
}

.panel {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
}

.row {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  align-items: center;
}

button {
  block-size: var(--control-h);
  padding-inline: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg);
  color: var(--text);
  font: inherit;
}

button:hover:not(:disabled) {
  border-color: var(--accent-border);
}

button:disabled {
  opacity: 0.5;
}

.skip {
  border-color: transparent;
  background: transparent;
  color: var(--text-dim);
}

.candidate {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  align-items: center;
  padding-block: var(--sp-1);
}

.candidate.disabled {
  opacity: 0.5;
}

.badge {
  padding: 0 var(--sp-1);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.summary {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  margin: 0;
}

.summary div {
  display: flex;
  gap: var(--sp-1);
}

.summary dt {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.summary dd {
  margin: 0;
  font-family: var(--mono);
  font-size: var(--fs-xs);
}

.checks {
  display: grid;
  gap: var(--sp-1);
  margin: 0;
  padding: 0;
  list-style: none;
}

.check {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1) var(--sp-2);
  align-items: baseline;
  font-size: var(--fs-xs);
}

.latency,
.detail {
  color: var(--text-dim);
  font-family: var(--mono);
}
</style>
