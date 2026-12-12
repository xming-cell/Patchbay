<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'

import {
  type AuthKind,
  type EffortLevel,
  type ModelMap,
  type Profile,
  type ProfileCreatePayload,
  type ProfileUpdatePayload,
} from '../../api/profiles'
import { useProfilesStore } from '../../stores/profiles'

const props = withDefaults(
  defineProps<{
    profile?: Profile | null
    validate?: boolean
    forceDefault?: boolean
    inlineError?: boolean
    submitLabel?: string
    allowCancel?: boolean
  }>(),
  {
    profile: null,
    validate: false,
    forceDefault: false,
    inlineError: false,
    submitLabel: '保存',
    allowCancel: true,
  },
)

const emit = defineEmits<{
  saved: [profile: Profile]
  cancel: []
  dirty: [value: boolean]
}>()

const store = useProfilesStore()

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
  name: props.profile?.name ?? '',
  base_url: props.profile?.base_url ?? '',
  model: props.profile?.model_map.main ?? '',
  effort: props.profile?.effort ?? '',
  auth_kind: props.profile?.auth_kind ?? 'auth_token',
  secret: '',
  clear_secret: false,
  is_default: props.profile?.is_default ?? props.forceDefault,
})

const errors = reactive({ name: '', base_url: '' })
const busy = ref(false)
const initialForm = JSON.stringify(form)

watch(
  form,
  () => {
    emit('dirty', JSON.stringify(form) !== initialForm)
  },
  { deep: true },
)

const heading = computed(() => (props.profile === null ? '新建配置' : '编辑配置'))
const doctorLabel = computed(() => {
  if (props.profile === null) {
    return ''
  }
  const labels: Record<string, string> = {
    untested: '未测试',
    running: '测试中',
    pass: '通过',
    fail: '失败',
  }
  return labels[store.doctorState(props.profile.id)] ?? '未测试'
})
const needsCredential = computed(() => form.auth_kind !== 'none')
const credentialLabel = computed(() => (form.auth_kind === 'api_key' ? 'API Key' : 'Token'))
const secretPlaceholder = computed(() => {
  if (props.profile?.has_secret === true) {
    return '已保存，留空不修改'
  }
  if (props.profile !== null) {
    return '未保存'
  }
  return credentialLabel.value === 'API Key' ? '粘贴 API Key' : '粘贴 Bearer token'
})

function modelMapForEdit(): Partial<ModelMap> {
  const base: ModelMap = props.profile?.model_map ?? {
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

function urlLooksValid(value: string): boolean {
  if (/\s/.test(value)) {
    return false
  }
  try {
    const parsed = new URL(value)
    return (parsed.protocol === 'http:' || parsed.protocol === 'https:') && parsed.hostname !== ''
  } catch {
    return false
  }
}

function validateForm(): boolean {
  errors.name = ''
  errors.base_url = ''
  if (!props.validate) {
    return true
  }
  const name = form.name.trim()
  if (name === '') {
    errors.name = '名称不能为空'
  } else if (name.length > 80) {
    errors.name = '名称不能超过 80 个字符'
  }
  const baseUrl = form.base_url.trim()
  if (baseUrl !== '' && !urlLooksValid(baseUrl)) {
    errors.base_url = 'Base URL 必须是 http(s) 地址'
  }
  return errors.name === '' && errors.base_url === ''
}

async function save(): Promise<void> {
  if (busy.value || !validateForm()) {
    return
  }
  busy.value = true
  try {
    const payloadBase = {
      name: form.name,
      base_url: form.base_url.trim() === '' ? null : form.base_url.trim(),
      auth_kind: form.auth_kind as AuthKind,
      model_map: modelMapForEdit(),
      effort: form.effort === '' ? null : (form.effort as EffortLevel),
      is_default: props.forceDefault ? true : form.is_default,
    }
    const secret = needsCredential.value && form.secret.trim() !== '' ? form.secret : null

    if (props.profile !== null) {
      const payload: ProfileUpdatePayload = { ...payloadBase }
      if (secret !== null) {
        payload.secret = secret
      }
      if (form.clear_secret) {
        payload.clear_secret = true
      }
      const updated = await store.update(props.profile.id, payload)
      if (updated !== null) {
        emit('saved', updated)
      }
      return
    }

    const payload: ProfileCreatePayload = { ...payloadBase }
    if (secret !== null) {
      payload.secret = secret
    }
    const created = await store.create(payload)
    if (created !== null) {
      emit('saved', created)
    }
  } finally {
    busy.value = false
  }
}

function testSelf(): void {
  if (props.profile !== null) {
    void store.runTest(props.profile.id)
  }
}
</script>

<template>
  <form class="profile-form" data-testid="profile-editor" novalidate @submit.prevent="save">
    <h2>{{ heading }}</h2>
    <div class="editor-grid">
      <label class="field">
        名称
        <input
          v-model="form.name"
          data-testid="field-name"
          type="text"
          autocomplete="off"
          :aria-invalid="errors.name !== ''"
        />
        <span v-if="errors.name" class="field-error" data-testid="error-name">{{ errors.name }}</span>
      </label>
      <label class="field">
        Base URL
        <input
          v-model="form.base_url"
          data-testid="field-base-url"
          type="url"
          autocomplete="off"
          :aria-invalid="errors.base_url !== ''"
        />
        <span v-if="errors.base_url" class="field-error" data-testid="error-base-url">
          {{ errors.base_url }}
        </span>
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
    <label v-if="needsCredential && profile?.has_secret === true" class="checkbox">
      <input v-model="form.clear_secret" type="checkbox" /> 清除已保存的凭据
    </label>
    <p v-if="profile !== null" class="hint">
      Doctor：{{ doctorLabel }}
      {{ store.doctorDetail(profile.id) }}
    </p>
    <p v-if="inlineError && store.error" class="error" role="alert" data-testid="form-error">
      {{ store.error }}
    </p>
    <div class="editor-actions">
      <button
        v-if="profile !== null"
        type="button"
        data-testid="editor-test"
        :disabled="store.running[profile.id]"
        @click="testSelf"
      >
        测试连接
      </button>
      <button type="submit" data-testid="save-profile" :disabled="busy">{{ submitLabel }}</button>
      <button v-if="allowCancel" type="button" @click="emit('cancel')">取消</button>
    </div>
  </form>
</template>

<style scoped>
.profile-form {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
}

h2 {
  color: var(--text);
  font-size: var(--fs-base);
  font-weight: 600;
}

.editor-grid {
  display: grid;
  gap: var(--sp-3);
}

.field {
  display: grid;
  gap: var(--sp-1);
  min-inline-size: 0;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.field input,
.field select {
  block-size: var(--control-h);
  padding-inline: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg);
  color: var(--text);
  font: inherit;
}

.field-error {
  color: var(--danger);
  font-size: var(--fs-xs);
}

.checkbox {
  display: flex;
  gap: var(--sp-1);
  align-items: center;
  font-size: var(--fs-sm);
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

.editor-actions {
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

@media (min-width: 40rem) {
  .editor-grid {
    grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
  }
}
</style>
