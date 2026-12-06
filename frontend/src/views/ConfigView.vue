<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'

import {
  getLocalToken,
  setLocalToken,
  type AuthKind,
  type EffortLevel,
  type ModelMap,
  type Profile,
  type ProfileCreatePayload,
  type ProfileUpdatePayload,
} from '../api/profiles'
import { useProfilesStore, type DoctorState } from '../stores/profiles'

const store = useProfilesStore()

const statusLabel: Record<DoctorState, string> = {
  untested: '未测试',
  running: '测试中',
  pass: '通过',
  fail: '失败',
}

const sourceLabel: Record<Profile['source'], string> = {
  manual: '手动',
  native: '本机',
  ccswitch: 'CC Switch',
}

interface EditorForm {
  name: string
  base_url: string
  model: string
  effort: string
  auth_kind: string
  secret: string
  clear_secret: boolean
  is_default: boolean
}

const form = reactive<EditorForm>({
  name: '',
  base_url: '',
  model: '',
  effort: '',
  auth_kind: 'auth_token',
  secret: '',
  clear_secret: false,
  is_default: false,
})

const needsCredential = computed(() => form.auth_kind !== 'none')
const credentialLabel = computed(() => (form.auth_kind === 'api_key' ? 'API Key' : 'Token'))
const secretPlaceholder = computed(() => {
  if (editingProfile.value?.has_secret === true) {
    return '已保存，留空不修改'
  }
  if (editingId.value !== null) {
    return '未保存'
  }
  return credentialLabel.value === 'API Key' ? '粘贴 API Key' : '粘贴 Bearer token'
})

const tokenReady = ref(getLocalToken() !== null)
const tokenInput = ref('')
const editorOpen = ref(false)
const editingId = ref<string | null>(null)
const editingProfile = ref<Profile | null>(null)
const selectedIds = ref<string[]>([])
const importMessage = ref('')

function hostOf(url: string | null): string {
  if (!url) {
    return '未填 Base URL'
  }
  try {
    return new URL(url).host
  } catch {
    return url
  }
}

function applyToken(): void {
  setLocalToken(tokenInput.value)
  tokenReady.value = getLocalToken() !== null
  tokenInput.value = ''
  void store.load()
}

function resetForm(): void {
  Object.assign(form, {
    name: '',
    base_url: '',
    model: '',
    effort: '',
    auth_kind: 'auth_token',
    secret: '',
    clear_secret: false,
    is_default: false,
  })
}

function startCreate(): void {
  editorOpen.value = true
  editingId.value = null
  editingProfile.value = null
  resetForm()
}

function startEdit(profile: Profile): void {
  editorOpen.value = true
  editingId.value = profile.id
  editingProfile.value = profile
  Object.assign(form, {
    name: profile.name,
    base_url: profile.base_url ?? '',
    model: profile.model_map.main ?? '',
    effort: profile.effort ?? '',
    auth_kind: profile.auth_kind,
    secret: '',
    clear_secret: false,
    is_default: profile.is_default,
  })
}

function closeEditor(): void {
  editorOpen.value = false
  editingId.value = null
  editingProfile.value = null
  resetForm()
}

function modelMapForEdit(): Partial<ModelMap> {
  const base: ModelMap = editingProfile.value?.model_map ?? {
    main: null,
    opus: null,
    sonnet: null,
    haiku: null,
    fable: null,
    small_fast: null,
    subagent: null,
  }
  return { ...base, main: form.model.trim() === '' ? null : form.model.trim() }
}

async function save(): Promise<void> {
  const payloadBase = {
    name: form.name,
    base_url: form.base_url.trim() === '' ? null : form.base_url.trim(),
    auth_kind: form.auth_kind as AuthKind,
    model_map: modelMapForEdit(),
    effort: form.effort === '' ? null : (form.effort as EffortLevel),
    is_default: form.is_default,
  }
  const secret = needsCredential.value && form.secret.trim() !== '' ? form.secret : null

  if (editingId.value !== null) {
    const payload: ProfileUpdatePayload = { ...payloadBase }
    if (secret !== null) {
      payload.secret = secret
    }
    if (form.clear_secret) {
      payload.clear_secret = true
    }
    const updated = await store.update(editingId.value, payload)
    if (updated !== null) {
      closeEditor()
    }
    return
  }

  const payload: ProfileCreatePayload = { ...payloadBase }
  if (secret !== null) {
    payload.secret = secret
  }
  const created = await store.create(payload)
  if (created !== null) {
    closeEditor()
  }
}

function selectDefault(profile: Profile): void {
  if (!profile.is_default) {
    void store.setDefault(profile.id)
  }
}

function selectDefaultById(event: Event): void {
  const id = (event.target as HTMLSelectElement).value
  if (id === '') {
    return
  }
  const profile = store.profiles.find((item) => item.id === id)
  if (profile !== undefined) {
    selectDefault(profile)
  }
}

function testProfile(profile: Profile): void {
  void store.runTest(profile.id)
}

function testEditing(): void {
  if (editingId.value !== null) {
    void store.runTest(editingId.value)
  }
}

function removeProfile(profile: Profile): void {
  void store.remove(profile.id)
}

async function openImport(): Promise<void> {
  selectedIds.value = []
  importMessage.value = ''
  await store.loadPreview()
}

function closeImport(): void {
  selectedIds.value = []
  importMessage.value = ''
  store.closePreview()
}

async function doImport(): Promise<void> {
  const selections = selectedIds.value.map((source_id) => ({ source_id }))
  const result = await store.importSelected(selections)
  if (result === null) {
    return
  }
  selectedIds.value = []
  const parts = ['已导入 ' + result.created.length + ' 份']
  if (result.skipped.length > 0) {
    parts.push('跳过 ' + result.skipped.length + ' 份')
  }
  if (result.errors.length > 0) {
    parts.push('失败 ' + result.errors.length + ' 份：' + result.errors.map((item) => item.message).join('；'))
  }
  importMessage.value = parts.join('，')
}

onMounted(() => {
  void store.load()
})
</script>

<template>
  <div class="config">
    <h1 class="visually-hidden">配置</h1>

    <div class="default-picker">
      <label class="default-picker-label" for="default-profile-select">默认配置</label>
      <select
        id="default-profile-select"
        class="default-select"
        :value="store.defaultProfile?.id ?? ''"
        :disabled="store.loading || store.profiles.length === 0"
        @change="selectDefaultById"
      >
        <option value="">未选择</option>
        <option v-for="profile in store.profiles" :key="profile.id" :value="profile.id">
          {{ profile.name }}
        </option>
      </select>
      <p class="hint">新对话默认使用这份配置；已有对话不跟着改。</p>
    </div>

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

    <p v-if="store.loading" class="hint">加载中…</p>
    <p v-if="store.error" class="error" role="alert">{{ store.error }}</p>

    <p v-if="!store.loading && store.profiles.length === 0" class="empty" data-testid="empty-state">
      还没有配置。可以从 CC Switch 导入，或手动添加。
    </p>
    <p
      v-else-if="!store.loading && store.defaultProfile === null"
      class="hint"
      data-testid="no-default"
    >
      未选默认配置：新对话前请选一份。
    </p>

    <ul v-if="store.profiles.length > 0" class="profile-list">
      <li
        v-for="profile in store.profiles"
        :key="profile.id"
        class="profile-row"
        data-testid="profile-row"
      >
        <label class="default-radio">
          <input
            type="radio"
            name="default-profile"
            :checked="profile.is_default"
            :aria-label="'设为默认：' + profile.name"
            @change="selectDefault(profile)"
          />
          默认
        </label>
        <div class="profile-body">
          <div class="profile-title">
            <strong>{{ profile.name }}</strong>
            <span class="badge">{{ sourceLabel[profile.source] }}</span>
            <span class="badge">{{ profile.has_secret ? '已保存 token' : 'token 缺失' }}</span>
          </div>
          <div class="profile-meta">
            <span>{{ profile.model_map.main ?? '未指定模型' }}</span>
            <span>{{ hostOf(profile.base_url) }}</span>
            <span v-if="profile.effort">{{ profile.effort }}</span>
          </div>
          <div class="doctor" :data-state="store.doctorState(profile.id)">
            <span class="status-dot" :data-state="store.doctorState(profile.id)" />
            <span>{{ statusLabel[store.doctorState(profile.id)] }}</span>
            <span v-if="store.doctorDetail(profile.id)" class="doctor-detail">
              {{ store.doctorDetail(profile.id) }}
            </span>
          </div>
        </div>
        <div class="row-actions">
          <button type="button" data-testid="edit-profile" @click="startEdit(profile)">编辑</button>
          <button
            type="button"
            data-testid="test-profile"
            :disabled="store.running[profile.id]"
            @click="testProfile(profile)"
          >
            {{ store.running[profile.id] ? '测试中…' : '测试' }}
          </button>
          <button type="button" data-testid="delete-profile" @click="removeProfile(profile)">
            删除
          </button>
        </div>
      </li>
    </ul>

    <form v-if="editorOpen" class="editor" data-testid="profile-editor" @submit.prevent="save">
      <h2>{{ editingId === null ? '新建配置' : '编辑配置' }}</h2>
      <div class="editor-grid">
        <label class="field">
          名称
          <input v-model="form.name" data-testid="field-name" type="text" autocomplete="off" />
        </label>
        <label class="field">
          Base URL
          <input v-model="form.base_url" data-testid="field-base-url" type="url" autocomplete="off" />
        </label>
        <label class="field">
          Model
          <input v-model="form.model" data-testid="field-model" type="text" autocomplete="off" />
        </label>
        <label class="field">
          Effort
          <select v-model="form.effort" data-testid="field-effort">
            <option value="">未设置</option>
            <option value="low">low</option>
            <option value="medium">medium</option>
            <option value="high">high</option>
            <option value="xhigh">xhigh</option>
            <option value="max">max</option>
          </select>
        </label>
        <label class="field">
          鉴权方式
          <select v-model="form.auth_kind" data-testid="field-auth-kind">
            <option value="auth_token">Bearer token</option>
            <option value="api_key">API key</option>
            <option value="none">无鉴权</option>
          </select>
        </label>
        <label v-if="needsCredential" class="field">
          {{ credentialLabel }}
          <input
            v-model="form.secret"
            data-testid="field-secret"
            type="password"
            autocomplete="off"
            :placeholder="secretPlaceholder"
          />
        </label>
      </div>
      <label v-if="needsCredential && editingProfile?.has_secret === true" class="checkbox">
        <input v-model="form.clear_secret" type="checkbox" /> 清除已保存的凭据
      </label>
      <label class="checkbox">
        <input v-model="form.is_default" type="checkbox" /> 设为默认
      </label>
      <p v-if="editingId !== null" class="hint">
        Doctor：{{ statusLabel[store.doctorState(editingId)] }}
        {{ store.doctorDetail(editingId) }}
      </p>
      <div class="editor-actions">
        <button
          v-if="editingId !== null"
          type="button"
          data-testid="editor-test"
          :disabled="store.running[editingId]"
          @click="testEditing"
        >
          测试连接
        </button>
        <button type="submit" data-testid="save-profile">保存</button>
        <button type="button" @click="closeEditor">取消</button>
      </div>
    </form>

    <section v-if="store.preview" class="import" data-testid="import-panel">
      <h2>从 CC Switch 导入</h2>
      <p class="hint">{{ store.preview.db_path }}</p>
      <p v-if="store.preview.warnings.length > 0" class="warn">
        {{ store.preview.warnings.join('；') }}
      </p>
      <p v-if="store.preview.candidates.length === 0" class="hint">没有可导入的 Claude provider。</p>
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
      <div class="editor-actions">
        <button
          type="button"
          data-testid="import-selected"
          :disabled="selectedIds.length === 0 || store.importing"
          @click="doImport"
        >
          导入所选（{{ selectedIds.length }}）
        </button>
        <button type="button" @click="closeImport">取消</button>
      </div>
    </section>

    <p v-if="importMessage" class="hint" data-testid="import-message">{{ importMessage }}</p>

    <footer class="config-foot">
      <div class="foot-actions">
        <button type="button" data-testid="create-profile" @click="startCreate">手动添加</button>
        <button type="button" data-testid="open-import" :disabled="store.previewing" @click="openImport">
          从 CC Switch 导入
        </button>
      </div>
      <p class="hint">本页只写 Patchbay 自己的配置；不写 ~/.claude、CC Switch DB、系统环境变量。项目 settings / hooks / MCP 未加载。</p>
    </footer>
  </div>
</template>

<style scoped>
.config {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
  max-inline-size: 60rem;
  margin: 0 auto;
  text-align: start;
}

.visually-hidden {
  position: absolute;
  overflow: hidden;
  inline-size: var(--bw);
  block-size: var(--bw);
  clip-path: inset(50%);
  white-space: nowrap;
}

.default-picker {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
}

.default-picker-label {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.default-select,
.field input,
.field select,
.auth-row input {
  block-size: var(--control-h);
  padding-inline: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg);
  color: var(--text);
  font: inherit;
}

.default-select:focus,
.field input:focus,
.field select:focus,
.auth-row input:focus {
  outline: var(--bw) solid var(--accent);
  outline-offset: var(--bw);
}

.hint,
.empty {
  color: var(--text-dim);
  font-size: var(--fs-sm);
  line-height: 1.6;
}

.error {
  padding: var(--sp-2) var(--sp-3);
  border-inline-start: var(--bw) solid var(--accent);
  border-radius: var(--r-sm);
  background: var(--accent-bg);
}

.warn {
  padding: var(--sp-2) var(--sp-3);
  border-inline-start: var(--bw) solid var(--accent-border);
  border-radius: var(--r-sm);
  font-size: var(--fs-sm);
}

.head-actions,
.editor-actions,
.row-actions,
.auth-row,
.foot-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  align-items: center;
}

.auth,
.editor,
.import {
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
}

.auth-row input {
  flex: 1 1 16rem;
}

.profile-list,
.candidate {
  list-style: none;
  padding: 0;
}

.profile-list {
  display: grid;
  gap: var(--sp-2);
}

.profile-row {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  gap: var(--sp-3);
  align-items: start;
  min-block-size: var(--profile-row-h);
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface);
}

.default-radio {
  display: flex;
  gap: var(--sp-1);
  align-items: center;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.profile-body {
  display: grid;
  gap: var(--sp-1);
  min-inline-size: 0;
}

.profile-title {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  align-items: center;
  color: var(--text);
}

.badge {
  padding: 0 var(--sp-1);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.profile-meta {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  color: var(--text-dim);
  font-family: var(--mono);
  font-size: var(--fs-xs);
}

.doctor {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1);
  align-items: center;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.doctor[data-state='running'] {
  color: var(--accent);
}

.doctor-detail {
  color: var(--text-dim);
}

.field {
  display: grid;
  gap: var(--sp-1);
  min-inline-size: 0;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.editor-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
  gap: var(--sp-3);
}

.checkbox {
  display: flex;
  gap: var(--sp-1);
  align-items: center;
  margin-block: var(--sp-2);
  font-size: var(--fs-sm);
}

.config button {
  block-size: var(--control-h);
  padding-inline: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg);
  color: var(--text);
  font: inherit;
}

.config button:hover:not(:disabled) {
  border-color: var(--accent-border);
}

.config button:disabled {
  cursor: not-allowed;
  opacity: 0.5;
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

.config-foot {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  margin-block-start: var(--sp-2);
  padding-block-start: var(--sp-3);
  border-block-start: var(--bw) solid var(--border);
}
</style>
