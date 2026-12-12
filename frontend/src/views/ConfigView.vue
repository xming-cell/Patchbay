<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ChevronLeft, Star } from 'lucide-vue-next'

import ProfileForm from '../components/config/ProfileForm.vue'
import DangerConfirmDialog from '../components/ui/DangerConfirmDialog.vue'
import Button from '../components/ui/Button.vue'
import { getLocalToken, setLocalToken, type Profile } from '../api/profiles'
import { useProfilesStore, type DoctorState } from '../stores/profiles'

type ConfigMode = 'detail' | 'edit' | 'import' | 'empty'

const emit = defineEmits<{ close: [] }>()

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

const tokenReady = ref(getLocalToken() !== null)
const tokenInput = ref('')
const mode = ref<ConfigMode>('empty')
const selectedId = ref<string | null>(null)
const editingProfile = ref<Profile | null>(null)
const selectedIds = ref<string[]>([])
const importMessage = ref('')
const editorDirty = ref(false)
const discardOpen = ref(false)
const deleteOpen = ref(false)
const deleting = ref(false)
const pendingAction = ref<(() => void) | null>(null)

const selectedProfile = computed(
  () => store.profiles.find((profile) => profile.id === selectedId.value) ?? null,
)

function hostOf(url: string | null): string {
  if (!url) return '未填 Base URL'
  try {
    return new URL(url).host
  } catch {
    return url
  }
}

function syncMode(): void {
  if (store.loading) return
  if (store.profiles.length === 0) {
    mode.value = 'empty'
    selectedId.value = null
    return
  }
  if (mode.value === 'empty') mode.value = 'detail'
  if (selectedId.value === null) {
    selectedId.value = store.defaultProfile?.id ?? store.profiles[0]!.id
  }
}

function applyToken(): void {
  setLocalToken(tokenInput.value)
  tokenReady.value = getLocalToken() !== null
  tokenInput.value = ''
  void store.load().then(syncMode)
}

function selectProfile(profile: Profile): void {
  if (profile.id === selectedId.value && mode.value !== 'edit') return
  const proceed = (): void => {
    selectedId.value = profile.id
    editingProfile.value = null
    editorDirty.value = false
    mode.value = 'detail'
  }
  if (mode.value === 'edit' && editorDirty.value) {
    pendingAction.value = proceed
    discardOpen.value = true
  } else {
    proceed()
  }
}

async function setDefault(profile: Profile): Promise<void> {
  if (profile.is_default) return
  await store.setDefault(profile.id)
  if (store.error === null) {
    selectedId.value = profile.id
  }
}

function startCreate(): void {
  editingProfile.value = null
  editorDirty.value = false
  mode.value = 'edit'
  selectedId.value = null
}

function startEdit(profile: Profile): void {
  editingProfile.value = profile
  editorDirty.value = false
  mode.value = 'edit'
  selectedId.value = profile.id
}

function closeEditor(): void {
  editorDirty.value = false
  mode.value = 'detail'
  if (editingProfile.value !== null) {
    selectedId.value = editingProfile.value.id
  }
  editingProfile.value = null
  syncMode()
}

function onProfileSaved(profile: Profile): void {
  editingProfile.value = profile
  closeEditor()
}

function testProfile(profile: Profile): void {
  void store.runTest(profile.id)
}

function askDelete(profile: Profile): void {
  selectedId.value = profile.id
  deleteOpen.value = true
}

async function confirmDelete(): Promise<void> {
  if (selectedProfile.value === null || deleting.value) return
  deleting.value = true
  const removed = await store.remove(selectedProfile.value.id)
  deleting.value = false
  deleteOpen.value = false
  if (removed) {
    selectedId.value = store.defaultProfile?.id ?? store.profiles[0]?.id ?? null
    syncMode()
  }
}

async function openImport(): Promise<void> {
  selectedIds.value = []
  importMessage.value = ''
  mode.value = 'import'
  await store.loadPreview()
  if (store.preview === null) {
    mode.value = 'detail'
  }
}

function closeImport(): void {
  selectedIds.value = []
  importMessage.value = ''
  store.closePreview()
  mode.value = store.profiles.length === 0 ? 'empty' : 'detail'
}

async function doImport(): Promise<void> {
  const selections = selectedIds.value.map((source_id) => ({ source_id }))
  const result = await store.importSelected(selections)
  if (result === null) return
  selectedIds.value = []
  const parts = ['已导入 ' + result.created.length + ' 份']
  if (result.skipped.length > 0) parts.push('跳过 ' + result.skipped.length + ' 份')
  if (result.errors.length > 0) {
    parts.push('失败 ' + result.errors.length + ' 份：' + result.errors.map((item) => item.message).join('；'))
  }
  importMessage.value = parts.join('，')
  mode.value = 'detail'
  if (result.created.length > 0) {
    selectedId.value = result.created[0]!.id
  }
  syncMode()
}

function cancelDiscard(): void {
  discardOpen.value = false
  pendingAction.value = null
}

function confirmDiscard(): void {
  discardOpen.value = false
  editorDirty.value = false
  const action = pendingAction.value
  pendingAction.value = null
  action?.()
  if (action === null) emit('close')
}

function requestClose(): void {
  if (mode.value === 'edit' && editorDirty.value) {
    pendingAction.value = null
    discardOpen.value = true
  } else {
    emit('close')
  }
}

defineExpose({ requestClose })

onMounted(() => {
  void store.load().then(syncMode)
})
</script>

<template>
  <div class="config-master-detail" data-testid="config-master-detail">
    <section v-if="!tokenReady" class="auth" data-testid="auth-panel">
      <p>本地 API 需要 <code>runtime.json</code> 里的访问令牌；粘贴后只保存在内存。</p>
      <div class="auth-row">
        <input v-model="tokenInput" data-testid="local-token" type="password" placeholder="本地访问令牌" />
        <Button type="button" variant="primary" @click="applyToken">连接</Button>
      </div>
    </section>

    <p v-if="store.loading" class="loading">加载配置中…</p>
    <p v-if="store.error" class="error" role="alert">{{ store.error }}</p>

    <aside class="config-list-pane" aria-label="配置列表">
      <div class="default-summary">
        默认：<strong>{{ store.defaultProfile?.name ?? '未选择' }}</strong>
        <span v-if="store.defaultProfile?.model_map.main">
          · {{ store.defaultProfile.model_map.main }}
        </span>
      </div>

      <div v-if="store.profiles.length > 0" class="profile-list">
        <div
          v-for="profile in store.profiles"
          :key="profile.id"
          class="profile-row"
          :class="{ selected: selectedId === profile.id }"
          data-testid="profile-row"
          role="button"
          tabindex="0"
          @click="selectProfile(profile)"
          @keydown.enter="selectProfile(profile)"
          @keydown.space.prevent="selectProfile(profile)"
        >
          <button
            type="button"
            class="star"
            :class="{ active: profile.is_default }"
            :data-testid="'default-star-' + profile.id"
            :aria-label="profile.is_default ? '默认配置：' + profile.name : '设为默认：' + profile.name"
            :aria-pressed="profile.is_default"
            @click.stop="setDefault(profile)"
          >
            <Star :size="14" :fill="profile.is_default ? 'currentColor' : 'none'" />
          </button>
          <span class="profile-copy">
            <strong>{{ profile.name }}</strong>
            <span>{{ hostOf(profile.base_url) }} · {{ profile.model_map.main ?? '未指定模型' }}</span>
            <span class="profile-state">
              {{ sourceLabel[profile.source] }} · {{ profile.has_secret ? '已保存 token' : 'token 缺失' }}
            </span>
          </span>
        </div>
      </div>

      <div v-else-if="!store.loading" class="list-empty">还没有配置</div>

      <div class="list-actions">
        <Button data-testid="create-profile" variant="primary" @click="startCreate">＋ 添加</Button>
        <Button data-testid="open-import" :disabled="store.previewing" @click="openImport">导入</Button>
      </div>
    </aside>

    <main class="config-detail-pane">
      <section
        v-if="mode === 'empty'"
        class="mode-empty"
        data-testid="config-empty"
      >
        <div class="empty-mark">配置</div>
        <h2>还没有任何配置</h2>
        <p>配置决定用哪个端点、哪个模型；新对话默认使用标记为默认的那一份。</p>
        <div class="empty-actions">
          <Button variant="primary" data-testid="create-profile" @click="startCreate">＋ 手动添加</Button>
          <Button data-testid="open-import" :disabled="store.previewing" @click="openImport">从 CC Switch 导入</Button>
        </div>
        <button type="button" class="text-link" @click="openImport">读本机 ~/.claude/settings.json</button>
      </section>

      <section v-else-if="mode === 'edit'" class="mode-edit">
        <button type="button" class="back-button" @click="closeEditor">
          <ChevronLeft :size="14" /> 返回
        </button>
        <ProfileForm
          :key="editingProfile?.id ?? 'new'"
          :profile="editingProfile"
          :validate="true"
          :force-default="editingProfile?.is_default ?? false"
          :inline-error="true"
          @saved="onProfileSaved"
          @cancel="closeEditor"
          @dirty="editorDirty = $event"
        />
      </section>

      <section v-else-if="mode === 'import'" class="mode-import" data-testid="import-panel">
        <button type="button" class="back-button" @click="closeImport">
          <ChevronLeft :size="14" /> 返回
        </button>
        <h2>从 CC Switch 导入</h2>
        <p v-if="store.previewing" class="hint">正在读取候选…</p>
        <template v-else-if="store.preview">
          <p class="hint">{{ store.preview.db_path }}</p>
          <p v-if="store.preview.warnings.length" class="warn">{{ store.preview.warnings.join('；') }}</p>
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
        </template>
        <div class="import-actions">
          <Button
            type="button"
            variant="primary"
            data-testid="import-selected"
            :disabled="selectedIds.length === 0 || store.importing"
            @click="doImport"
          >
            导入所选（{{ selectedIds.length }}）
          </Button>
          <Button type="button" @click="closeImport">取消</Button>
        </div>
        <p v-if="importMessage" class="hint" data-testid="import-message">{{ importMessage }}</p>
      </section>

      <section v-else-if="selectedProfile" class="mode-detail">
        <p v-if="importMessage" class="import-result" data-testid="import-message">
          {{ importMessage }}
        </p>
        <div class="detail-title">
          <div>
            <h2>{{ selectedProfile.name }}</h2>
            <span class="badge">{{ sourceLabel[selectedProfile.source] }}</span>
            <span v-if="selectedProfile.is_default" class="badge">默认</span>
          </div>
        </div>
        <dl class="detail-grid">
          <dt>Base URL</dt><dd>{{ selectedProfile.base_url ?? '未设置' }}</dd>
          <dt>Model</dt><dd>{{ selectedProfile.model_map.main ?? '未指定' }}</dd>
          <dt>Effort</dt><dd>{{ selectedProfile.effort ?? '未设置' }}</dd>
          <dt>鉴权</dt><dd>{{ selectedProfile.auth_kind === 'none' ? '无鉴权' : selectedProfile.auth_kind === 'api_key' ? 'API Key' : 'Bearer token' }} · {{ selectedProfile.has_secret ? '已保存' : '缺失' }}</dd>
          <dt>来源</dt><dd>{{ selectedProfile.source_id ?? 'Patchbay' }}</dd>
        </dl>
        <div class="doctor" :data-state="store.doctorState(selectedProfile.id)">
          <span class="status-dot" :data-state="store.doctorState(selectedProfile.id)" />
          <span>{{ statusLabel[store.doctorState(selectedProfile.id)] }}</span>
          <span v-if="store.doctorDetail(selectedProfile.id)" class="doctor-detail">
            {{ store.doctorDetail(selectedProfile.id) }}
          </span>
        </div>
        <div class="detail-actions">
          <Button
            data-testid="test-profile"
            :disabled="store.running[selectedProfile.id]"
            @click="testProfile(selectedProfile)"
          >
            {{ store.running[selectedProfile.id] ? '测试中…' : '测试连接' }}
          </Button>
          <Button variant="primary" data-testid="edit-profile" @click="startEdit(selectedProfile)">编辑</Button>
          <Button
            variant="danger"
            data-testid="delete-profile"
            @click="askDelete(selectedProfile)"
          >
            删除
          </Button>
        </div>
      </section>

      <section v-else class="mode-empty">
        左侧选一份配置
      </section>
    </main>

    <footer class="config-foot">
      本页只写 Patchbay 自己的配置；不写 ~/.claude、CC Switch DB、系统环境变量。
      <span title="项目 settings / hooks / MCP 未加载">ⓘ</span>
    </footer>
  </div>

  <DangerConfirmDialog
    :open="discardOpen"
    title="放弃未保存的修改？"
    description="当前编辑尚未保存，继续后修改会丢失。"
    confirm-label="放弃修改"
    confirm-test-id="confirm-discard"
    cancel-test-id="cancel-discard"
    @cancel="cancelDiscard"
    @confirm="confirmDiscard"
  />

  <DangerConfirmDialog
    :open="deleteOpen"
    title="删除配置"
    :description="selectedProfile ? '删除「' + selectedProfile.name + '」？不影响历史与 ~/.claude。' : '删除这份配置？'"
    confirm-label="删除"
    :busy="deleting"
    confirm-test-id="confirm-delete"
    cancel-test-id="cancel-delete"
    @cancel="deleteOpen = false"
    @confirm="confirmDelete"
  />
</template>

<style scoped>
.config-master-detail {
  display: grid;
  grid-template-columns: var(--pane-list-w) minmax(0, 1fr);
  grid-template-rows: minmax(0, 1fr) var(--topbar-h);
  min-block-size: 100%;
  text-align: start;
}

.auth,
.loading,
.error {
  grid-column: 1 / -1;
  margin: var(--sp-3);
}

.auth {
  align-self: start;
  padding: var(--sp-3);
  border-inline-start: var(--bw) solid var(--accent);
  background: var(--surface-2);
}

.auth-row {
  display: flex;
  gap: var(--sp-2);
}

.auth-row input {
  flex: 1;
  min-inline-size: 0;
  block-size: var(--control-h);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg);
  color: var(--text);
  padding-inline: var(--sp-2);
}

.error {
  color: var(--danger);
}

.config-list-pane {
  grid-row: 1;
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto;
  min-inline-size: 0;
  border-inline-end: var(--bw) solid var(--border);
  background: var(--surface);
}

.default-summary {
  block-size: var(--topbar-h);
  padding: var(--sp-3);
  border-block-end: var(--bw) solid var(--border);
  color: var(--text-dim);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.profile-list {
  overflow-y: auto;
  min-block-size: 0;
  padding-block: var(--sp-2);
}

.profile-row {
  position: relative;
  display: grid;
  grid-template-columns: var(--control-h) minmax(0, 1fr);
  align-items: center;
  gap: var(--sp-1);
  inline-size: 100%;
  block-size: var(--row-h-lg);
  padding-inline: var(--sp-2);
  border: 0;
  border-inline-start: calc(var(--bw) * 2) solid transparent;
  background: transparent;
  color: var(--text);
  text-align: start;
  cursor: pointer;
}

.profile-row:hover,
.profile-row.selected {
  background: var(--accent-bg);
}

.profile-row.selected {
  border-inline-start-color: var(--accent);
}

.star {
  display: grid;
  place-items: center;
  inline-size: var(--control-h);
  block-size: var(--control-h);
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--text-dim);
  cursor: pointer;
}

.star.active {
  color: var(--accent);
}

.profile-copy {
  display: grid;
  min-inline-size: 0;
}

.profile-copy strong,
.profile-copy span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.profile-copy span {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.profile-state {
  color: var(--text-dim);
}

.import-result {
  margin: 0 0 var(--sp-4);
  padding: var(--sp-2) var(--sp-3);
  border-inline-start: var(--bw) solid var(--accent);
  background: var(--accent-bg);
  color: var(--text);
}

.list-actions {
  display: flex;
  gap: var(--sp-2);
  padding: var(--sp-3);
  border-block-start: var(--bw) solid var(--border);
}

.list-empty {
  padding: var(--sp-4);
  color: var(--text-dim);
}

.config-detail-pane {
  grid-row: 1;
  min-inline-size: 0;
  min-block-size: 0;
  overflow-y: auto;
  background: var(--surface-2);
}

.config-foot {
  grid-column: 1 / -1;
  grid-row: 2;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-inline: var(--sp-3);
  border-block-start: var(--bw) solid var(--border);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.mode-detail,
.mode-edit,
.mode-import,
.mode-empty {
  min-block-size: 100%;
  padding: var(--sp-5);
}

.mode-empty {
  display: grid;
  place-content: center;
  justify-items: center;
  text-align: center;
}

.mode-empty h2,
.detail-title h2,
.mode-import h2 {
  margin: 0;
  font-size: var(--fs-lg);
}

.empty-mark {
  display: grid;
  place-items: center;
  inline-size: var(--sp-7);
  block-size: var(--sp-7);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  color: var(--text-dim);
}

.empty-actions,
.detail-actions,
.import-actions {
  display: flex;
  justify-content: flex-end;
  gap: var(--sp-2);
  margin-block-start: var(--sp-4);
}

.text-link,
.back-button {
  border: 0;
  background: transparent;
  color: var(--text-dim);
  cursor: pointer;
}

.back-button {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-1);
  margin-block-end: var(--sp-3);
  padding: 0;
}

.detail-title {
  display: flex;
  align-items: center;
  min-block-size: var(--topbar-h);
  margin-block-end: var(--sp-4);
  border-block-end: var(--bw) solid var(--border);
}

.detail-title h2 {
  display: inline;
  margin-inline-end: var(--sp-2);
}

.badge,
.candidate {
  font-size: var(--fs-xs);
}

.badge {
  display: inline-block;
  margin-inline-end: var(--sp-1);
  padding: 0 var(--sp-1);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  color: var(--text-dim);
}

.detail-grid {
  display: grid;
  grid-template-columns: 6.25rem minmax(0, 1fr);
  gap: var(--sp-2);
  margin: 0;
}

.detail-grid dt {
  color: var(--text-dim);
}

.detail-grid dd {
  min-inline-size: 0;
  margin: 0;
  overflow-wrap: anywhere;
}

.doctor {
  display: flex;
  gap: var(--sp-2);
  margin-block-start: var(--sp-4);
  color: var(--text-dim);
}

.hint,
.warn,
.candidate {
  color: var(--text-dim);
}

.warn {
  padding: var(--sp-2);
  border-inline-start: var(--bw) solid var(--warn);
}

.candidate {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  min-block-size: var(--row-h);
  border-block-end: var(--bw) solid var(--border);
}

.candidate.disabled {
  opacity: 0.5;
}

@media (max-width: 64rem) {
  .config-master-detail {
    grid-template-columns: var(--pane-list-w) minmax(0, 1fr);
  }
}

@media (max-width: 56.25rem) {
  .config-master-detail {
    grid-template-columns: minmax(0, 1fr);
  }

  .config-list-pane {
    grid-column: 1;
  }

  .config-detail-pane {
    grid-column: 1;
  }
}

@media (max-width: 56.25rem) and (orientation: portrait),
  (max-width: 56.25rem) {
  .config-master-detail {
    grid-template-columns: 1fr;
  }
}
</style>
