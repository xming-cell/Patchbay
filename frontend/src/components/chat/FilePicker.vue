<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { FileText, Folder, FolderUp, Search } from 'lucide-vue-next'
import Button from '../ui/Button.vue'
import Dialog from '../ui/Dialog.vue'
import { ApiError } from '../../api/client'
import { listWorkspaces, type WorkspaceEntry } from '../../api/workspaces'

const props = defineProps<{
  open: boolean
  root: string | null
}>()

const emit = defineEmits<{
  close: []
  pick: [relativePath: string]
}>()

const entries = ref<WorkspaceEntry[]>([])
const path = ref('')
const parent = ref<string | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)
const filter = ref('')

function normalize(value: string): string {
  return value.replace(/\\/g, '/').replace(/\/+$/, '')
}

const rootPath = computed(() => (props.root ? normalize(props.root) : ''))

function withinRoot(candidate: string | null): boolean {
  if (candidate === null) {
    return false
  }
  const target = normalize(candidate).toLowerCase()
  const root = rootPath.value.toLowerCase()
  if (target === root) {
    return true
  }
  if (root === '' || root === '/') {
    return target.startsWith('/')
  }
  return target.startsWith(root + '/')
}

const canGoUp = computed(() => withinRoot(parent.value))

function messageOf(reason: unknown): string {
  if (reason instanceof ApiError) {
    return reason.message
  }
  return reason instanceof Error ? reason.message : '无法读取目录'
}

async function load(target: string | null): Promise<void> {
  if (!props.root) {
    return
  }
  loading.value = true
  error.value = null
  try {
    const listing = await listWorkspaces(target ?? props.root, true)
    path.value = listing.path
    parent.value = listing.parent
    entries.value = listing.entries
  } catch (reason) {
    error.value = messageOf(reason)
  } finally {
    loading.value = false
  }
}

watch(
  () => props.open,
  (open) => {
    if (!open) {
      return
    }
    filter.value = ''
    entries.value = []
    path.value = props.root ?? ''
    parent.value = null
    void load(props.root)
  },
  { immediate: true },
)

const visibleEntries = computed(() => {
  const needle = filter.value.trim().toLowerCase()
  if (needle === '') {
    return entries.value
  }
  return entries.value.filter((entry) => entry.name.toLowerCase().includes(needle))
})

function relativeOf(target: string): string {
  const root = rootPath.value
  const normalized = normalize(target)
  const prefix = root === '' || root === '/' ? root : root + '/'
  return normalized.startsWith(prefix) ? normalized.slice(prefix.length) : normalized
}

function goUp(): void {
  if (canGoUp.value) {
    void load(parent.value)
  }
}

function activate(entry: WorkspaceEntry): void {
  if (entry.kind === 'file') {
    emit('pick', relativeOf(entry.path))
    emit('close')
    return
  }
  void load(entry.path)
}
</script>

<template>
  <Dialog :open="open" title="插入文件引用" variant="center" size="center" @close="emit('close')">
    <div class="file-picker">
      <div class="location-bar">
        <FolderUp :size="15" />
        <code class="location-path" data-testid="file-picker-path">{{ path || '正在读取…' }}</code>
      </div>
      <label class="filter">
        <Search :size="15" />
        <input
          v-model="filter"
          type="text"
          autocomplete="off"
          placeholder="过滤当前目录"
          aria-label="过滤文件"
        />
      </label>

      <div class="entry-list" aria-label="文件列表">
        <button type="button" class="entry entry-up" :disabled="!canGoUp" @click="goUp">
          <FolderUp :size="16" />
          <span>上级目录</span>
        </button>

        <div v-if="loading" class="picker-note">读取中…</div>
        <div v-else-if="error" class="picker-note picker-error">{{ error }}</div>
        <div v-else-if="visibleEntries.length === 0" class="picker-note">
          这个目录下没有可引用的文件。
        </div>
        <button
          v-for="entry in visibleEntries"
          :key="entry.path"
          type="button"
          class="entry"
          :title="entry.path"
          @click="activate(entry)"
        >
          <Folder v-if="entry.kind === 'dir'" :size="16" />
          <FileText v-else :size="16" />
          <span class="entry-name">{{ entry.name }}</span>
        </button>
      </div>
    </div>

    <template #footer>
      <span class="picker-spacer" />
      <Button @click="emit('close')">取消</Button>
    </template>
  </Dialog>
</template>

<style scoped>
.file-picker {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  min-block-size: 22rem;
}

.location-bar {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-2) var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
  color: var(--text-dim);
}

.location-path {
  min-inline-size: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
  color: var(--text);
}

.filter {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-2) var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  color: var(--text-dim);
}

.filter input {
  inline-size: 100%;
  border: 0;
  outline: none;
  background: transparent;
  color: var(--text);
  font-size: var(--fs-sm);
}

.entry-list {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  gap: 0.125rem;
  min-block-size: 0;
  overflow: auto;
  padding: var(--sp-1);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
}

.entry {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  inline-size: 100%;
  min-inline-size: 0;
  padding: var(--sp-2);
  border: 0;
  border-radius: var(--r-sm);
  background: transparent;
  color: var(--text);
  text-align: start;
  font-size: var(--fs-sm);
}

.entry:hover:not(:disabled) {
  background: var(--surface-2);
}

.entry:disabled {
  opacity: 0.45;
}

.entry-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.picker-note {
  padding: var(--sp-3);
  color: var(--text-dim);
  text-align: center;
  font-size: var(--fs-sm);
}

.picker-error {
  color: var(--danger);
}

.picker-spacer {
  flex: 1 1 auto;
}
</style>
