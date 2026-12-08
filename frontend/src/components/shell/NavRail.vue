<script setup lang="ts">
import { ref } from 'vue'
import {
  Bot,
  Braces,
  LogOut,
  Network,
  Package,
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  Wrench,
} from 'lucide-vue-next'
import QuitDialog from './QuitDialog.vue'
import { requestShutdown } from '../../api/app'
import { useShellStore } from '../../stores/shell'

const shell = useShellStore()
const quitOpen = ref(false)
const quitting = ref(false)
const quitError = ref('')

function openQuit(): void {
  quitError.value = ''
  quitOpen.value = true
}

async function confirmQuit(): Promise<void> {
  if (quitting.value) {
    return
  }
  quitting.value = true
  quitError.value = ''
  try {
    await requestShutdown()
  } catch {
    quitError.value = '退出失败，请查看日志或直接关闭窗口'
  } finally {
    quitting.value = false
  }
}

const navItems = [
  { to: '/ai', label: 'AI', icon: Bot },
  { to: '/env', label: '环境变量', icon: Braces },
  { to: '/ports', label: '端口', icon: Network },
  { to: '/packages', label: '全局包', icon: Package },
  { to: '/tool-config', label: '工具配置', icon: Wrench },
] as const
</script>

<template>
  <aside class="rail" :class="{ expanded: shell.railExpanded }" aria-label="主导航">
    <div class="rail-top">
      <button
        type="button"
        class="rail-toggle"
        :title="shell.railExpanded ? '收起导航' : '展开导航'"
        :aria-label="shell.railExpanded ? '收起导航' : '展开导航'"
        :aria-expanded="shell.railExpanded"
        @click="shell.toggleRail"
      >
        <PanelLeftClose v-if="shell.railExpanded" :size="16" />
        <PanelLeftOpen v-else :size="16" />
      </button>
    </div>

    <nav class="rail-nav">
      <RouterLink
        v-for="item in navItems"
        :key="item.to"
        :to="item.to"
        class="rail-link"
        :title="item.label"
        :aria-label="item.label"
      >
        <component :is="item.icon" :size="18" />
        <span class="rail-label">{{ item.label }}</span>
      </RouterLink>
    </nav>

    <div class="rail-bottom">
      <button
        type="button"
        class="rail-link"
        title="设置"
        aria-label="设置"
        @click="shell.openSettings"
      >
        <Settings :size="18" />
        <span class="rail-label">设置</span>
      </button>
      <button
        type="button"
        class="rail-link"
        title="退出"
        aria-label="退出"
        data-testid="quit-app"
        @click="openQuit"
      >
        <LogOut :size="18" />
        <span class="rail-label">退出</span>
      </button>
      <p v-if="quitError" class="rail-quit-error" role="alert">{{ quitError }}</p>
    </div>
  </aside>

  <QuitDialog :open="quitOpen" :busy="quitting" @cancel="quitOpen = false" @confirm="confirmQuit" />
</template>

<style scoped>
.rail {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--sp-2);
  inline-size: var(--rail-w);
  block-size: 100vh;
  padding: var(--sp-2) 0;
  border-inline-end: var(--bw) solid var(--border);
  background: var(--surface);
  overflow: hidden;
  transition: inline-size 140ms ease;
}

.rail.expanded {
  align-items: stretch;
  inline-size: var(--rail-w-expanded);
}

.rail-top {
  display: flex;
  inline-size: 100%;
  justify-content: center;
}

.rail.expanded .rail-top {
  justify-content: flex-end;
  padding-inline: var(--sp-2);
}

.rail-toggle {
  display: grid;
  place-items: center;
  inline-size: var(--control-h);
  block-size: var(--control-h);
  padding: 0;
  border: 0;
  border-radius: var(--r-md);
  background: transparent;
  color: var(--text-dim);
}

.rail-toggle:hover {
  background: var(--surface-2);
  color: var(--text);
}

.rail-nav {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
  inline-size: 100%;
  padding-inline: var(--sp-2);
}

.rail-bottom {
  inline-size: 100%;
  margin-block-start: auto;
  padding-inline: var(--sp-2);
}

.rail-link {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--sp-3);
  inline-size: 100%;
  block-size: var(--control-h);
  padding: 0;
  border: 0;
  border-radius: var(--r-md);
  background: transparent;
  color: var(--text-dim);
  font-size: var(--fs-sm);
  text-align: start;
}

.rail.expanded .rail-link {
  justify-content: flex-start;
  padding-inline: var(--sp-2);
}

.rail-link:hover {
  background: var(--surface-2);
  color: var(--text);
}

.rail-link.router-link-active {
  background: var(--accent-bg);
  color: var(--accent);
}

.rail-quit-error {
  margin: var(--sp-1) 0 0;
  color: var(--danger);
  font-size: var(--fs-xs);
  line-height: 1.4;
}

.rail:not(.expanded) .rail-quit-error {
  display: none;
}

.rail-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rail:not(.expanded) .rail-label {
  display: none;
}

@media (max-width: 56.25rem) {
  .rail {
    position: fixed;
    inset-block: 0;
    inset-inline-start: 0;
    z-index: 30;
  }

  .rail.expanded {
    box-shadow: var(--shadow-overlay);
  }
}
</style>
