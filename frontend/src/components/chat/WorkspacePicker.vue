<script setup lang="ts">
import { computed, watch } from 'vue'
import { Clock, Folder, FolderUp, HardDrive } from 'lucide-vue-next'
import Button from '../ui/Button.vue'
import Dialog from '../ui/Dialog.vue'
import { useWorkspacesStore } from '../../stores/workspaces'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ close: [] }>()
const workspaces = useWorkspacesStore()

const canGoUp = computed(() => workspaces.listing?.parent != null)

watch(
  () => props.open,
  (open) => {
    if (open) {
      void workspaces.browse(workspaces.current ?? null)
    }
  },
  { immediate: true },
)

function go(path: string | null): void {
  void workspaces.browse(path)
}

function confirm(): void {
  const path = workspaces.listing?.path
  if (!path) {
    return
  }
  workspaces.choose(path)
  emit('close')
}
</script>

<template>
  <Dialog
    :open="open"
    title="选择工作区"
    variant="center"
    size="center"
    @close="emit('close')"
  >
    <div class="workspace-picker">
      <div class="location-bar">
        <FolderUp :size="15" />
        <code class="location-path">{{ workspaces.listing?.path ?? '正在读取…' }}</code>
      </div>

      <div class="picker-columns">
        <aside class="picker-side">
          <div class="picker-label">快捷入口</div>
          <button
            v-for="shortcut in workspaces.listing?.shortcuts ?? []"
            :key="shortcut.path"
            type="button"
            class="side-item"
            :title="shortcut.path"
            @click="go(shortcut.path)"
          >
            <HardDrive :size="15" />
            <span>{{ shortcut.name }}</span>
          </button>

          <template v-if="workspaces.recent.length > 0">
            <div class="picker-label recent-label">最近</div>
            <button
              v-for="path in workspaces.recent"
              :key="'recent-' + path"
              type="button"
              class="side-item"
              :title="path"
              @click="go(path)"
            >
              <Clock :size="15" />
              <span class="side-path">{{ path }}</span>
            </button>
          </template>
        </aside>

        <section class="picker-main" aria-label="目录列表">
          <button
            type="button"
            class="entry entry-up"
            :disabled="!canGoUp"
            @click="go(workspaces.listing?.parent ?? null)"
          >
            <FolderUp :size="16" />
            <span>上级目录</span>
          </button>

          <div v-if="workspaces.loading" class="picker-note">读取中…</div>
          <div v-else-if="workspaces.error" class="picker-note picker-error">
            {{ workspaces.error }}
          </div>
          <div
            v-else-if="(workspaces.listing?.entries.length ?? 0) === 0"
            class="picker-note"
          >
            这个目录下没有子目录。
          </div>
          <button
            v-for="entry in workspaces.listing?.entries ?? []"
            :key="entry.path"
            type="button"
            class="entry"
            :title="entry.path"
            @click="go(entry.path)"
          >
            <Folder :size="16" />
            <span>{{ entry.name }}</span>
          </button>
        </section>
      </div>
    </div>

    <template #footer>
      <span class="picker-spacer" />
      <Button @click="emit('close')">取消</Button>
      <Button variant="primary" :disabled="!workspaces.listing" @click="confirm">
        选择此文件夹
      </Button>
    </template>
  </Dialog>
</template>

<style scoped>
.workspace-picker {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
  min-block-size: 18rem;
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

.picker-columns {
  display: grid;
  grid-template-columns: 13rem minmax(0, 1fr);
  gap: var(--sp-3);
  min-block-size: 16rem;
}

.picker-side {
  display: flex;
  flex-direction: column;
  gap: 0.125rem;
  min-inline-size: 0;
  overflow: auto;
}

.picker-label {
  padding: var(--sp-1) var(--sp-2);
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.recent-label {
  margin-block-start: var(--sp-2);
}

.side-item,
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

.side-item:hover,
.entry:hover:not(:disabled) {
  background: var(--surface-2);
}

.side-path {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.picker-main {
  display: flex;
  flex-direction: column;
  gap: 0.125rem;
  min-inline-size: 0;
  overflow: auto;
  padding: var(--sp-1);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
}

.entry:disabled {
  opacity: 0.45;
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

@media (max-width: 40rem) {
  .picker-columns {
    grid-template-columns: minmax(0, 1fr);
  }

  .picker-side {
    max-block-size: 8rem;
  }
}
</style>
