<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { Check, ChevronDown, Cpu, Gauge } from 'lucide-vue-next'
import type { EffortLevel, ModelMap, Profile } from '../../api/profiles'

const props = defineProps<{
  profiles: Profile[]
  profileId: string | null
  model: string | null
  effort: EffortLevel | null
  disabled?: boolean
}>()

const emit = defineEmits<{
  select: [payload: { profileId: string; model: string }]
  effort: [value: EffortLevel | null]
}>()

const slots: Array<{ key: keyof ModelMap; label: string }> = [
  { key: 'main', label: '主模型' },
  { key: 'opus', label: 'Opus' },
  { key: 'sonnet', label: 'Sonnet' },
  { key: 'haiku', label: 'Haiku' },
  { key: 'fable', label: 'Fable' },
  { key: 'small_fast', label: '快速' },
  { key: 'subagent', label: '子代理' },
]

const efforts: EffortLevel[] = ['low', 'medium', 'high', 'xhigh', 'max']

const open = ref(false)
const root = ref<HTMLElement | null>(null)

const groups = computed(() =>
  props.profiles.map((profile) => {
    const seen = new Set<string>()
    const models: Array<{ model: string; label: string }> = []
    for (const slot of slots) {
      const value = profile.model_map[slot.key]
      if (typeof value !== 'string' || value.length === 0 || seen.has(value)) {
        continue
      }
      seen.add(value)
      models.push({ model: value, label: slot.label })
    }
    return { profile, models }
  }),
)

const activeProfile = computed(
  () => props.profiles.find((profile) => profile.id === props.profileId) ?? null,
)

const modelLabel = computed(() => {
  if (props.model) {
    return props.model
  }
  return activeProfile.value?.model_map.main ?? '默认模型'
})

const effortLabel = computed(() => props.effort ?? '默认')

function toggle(): void {
  if (!props.disabled) {
    open.value = !open.value
  }
}

function choose(profileId: string, model: string): void {
  emit('select', { profileId, model })
  open.value = false
}

function chooseEffort(value: EffortLevel | null): void {
  emit('effort', value)
  open.value = false
}

function onDocumentPointer(event: PointerEvent): void {
  if (!open.value) {
    return
  }
  const target = event.target
  if (target instanceof Node && root.value?.contains(target)) {
    return
  }
  open.value = false
}

onMounted(() => document.addEventListener('pointerdown', onDocumentPointer))
onBeforeUnmount(() => document.removeEventListener('pointerdown', onDocumentPointer))
</script>

<template>
  <div ref="root" class="model-menu">
    <button
      type="button"
      class="model-trigger"
      :disabled="disabled"
      :title="disabled ? '首条消息后配置已锁定' : '选择模型和推理强度'"
      @click="toggle"
    >
      <Cpu :size="14" />
      <span class="trigger-model">{{ modelLabel }}</span>
      <span class="trigger-effort">
        <Gauge :size="13" />
        Effort: {{ effortLabel }}
      </span>
      <ChevronDown :size="14" />
    </button>

    <div v-if="open" class="model-popover">
      <div class="popover-title">模型</div>
      <div v-for="group in groups" :key="group.profile.id" class="profile-group">
        <div class="profile-title">
          <span>{{ group.profile.name }}</span>
          <span v-if="group.profile.is_default" class="profile-badge">默认</span>
        </div>
        <button
          v-for="option in group.models"
          :key="group.profile.id + '-' + option.model"
          type="button"
          class="model-option"
          :class="{
            active: group.profile.id === profileId && option.model === model,
          }"
          @click="choose(group.profile.id, option.model)"
        >
          <span class="slot-label">{{ option.label }}</span>
          <span class="option-model">{{ option.model }}</span>
          <Check
            v-if="group.profile.id === profileId && option.model === model"
            :size="14"
          />
        </button>
        <div v-if="group.models.length === 0" class="empty-group">还没有设置模型</div>
      </div>

      <div class="popover-title effort-title">推理强度</div>
      <div class="effort-row">
        <button
          type="button"
          class="effort-chip"
          :class="{ active: effort === null }"
          @click="chooseEffort(null)"
        >
          默认
        </button>
        <button
          v-for="value in efforts"
          :key="value"
          type="button"
          class="effort-chip"
          :class="{ active: effort === value }"
          @click="chooseEffort(value)"
        >
          {{ value }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.model-menu {
  position: relative;
  min-inline-size: 0;
}

.model-trigger {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  max-inline-size: 24rem;
  block-size: var(--control-h);
  padding-inline: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-pill);
  background: var(--surface-2);
  color: var(--text);
  font-size: var(--fs-xs);
}

.model-trigger:hover:not(:disabled) {
  border-color: var(--border-strong);
}

.model-trigger:disabled {
  opacity: 0.6;
}

.trigger-model {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.trigger-effort {
  display: inline-flex;
  align-items: center;
  gap: 0.1875rem;
  color: var(--text-dim);
  flex: 0 0 auto;
}

.model-popover {
  position: absolute;
  inset-block-end: calc(100% + var(--sp-2));
  inset-inline-end: 0;
  z-index: 20;
  inline-size: min(26rem, calc(100vw - var(--sp-4)));
  max-block-size: 24rem;
  overflow-x: hidden;
  overflow-y: auto;
  padding: var(--sp-2);
  border: var(--bw) solid var(--border-strong);
  border-radius: var(--r-md);
  background: var(--surface);
  box-shadow: var(--shadow-overlay);
}

.popover-title {
  padding: var(--sp-1) var(--sp-2);
  color: var(--text-dim);
  font-size: var(--fs-xs);
  font-weight: 600;
}

.profile-group {
  padding-block: var(--sp-1);
}

.profile-title {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-1) var(--sp-2);
  font-size: var(--fs-xs);
  color: var(--text-dim);
}

.profile-badge {
  padding: 0 var(--sp-1);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-pill);
  font-size: var(--fs-xs);
}

.model-option {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  inline-size: 100%;
  padding: var(--sp-2);
  border: 0;
  border-radius: var(--r-sm);
  background: transparent;
  color: var(--text);
  text-align: start;
  font-size: var(--fs-sm);
}

.model-option:hover,
.model-option.active {
  background: var(--surface-2);
}

.slot-label {
  inline-size: 3.5rem;
  color: var(--text-dim);
  font-size: var(--fs-xs);
  flex: 0 0 auto;
}

.option-model {
  min-inline-size: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
}

.empty-group {
  padding: var(--sp-2);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.effort-title {
  margin-block-start: var(--sp-2);
  border-block-start: var(--bw) solid var(--border);
  padding-block-start: var(--sp-2);
}

.effort-row {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1);
  padding: var(--sp-1) var(--sp-2);
}

.effort-chip {
  padding: 0.125rem var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-pill);
  background: transparent;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.effort-chip.active {
  border-color: var(--accent-border);
  background: var(--accent-bg);
  color: var(--text);
}
</style>
