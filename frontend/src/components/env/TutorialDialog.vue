<script setup lang="ts">
interface Props {
  open: boolean
  message?: string
}

const props = withDefaults(defineProps<Props>(), { message: '' })

const emit = defineEmits<{
  close: []
}>()
</script>

<template>
  <div v-if="props.open" class="backdrop" data-testid="tutorial-dialog" @click.self="emit('close')">
    <section class="dialog" role="dialog" aria-modal="true" aria-labelledby="tutorial-title">
      <header class="dialog-head">
        <h2 id="tutorial-title">手动修改环境变量</h2>
        <button type="button" aria-label="关闭教程" data-testid="close-tutorial" @click="emit('close')">
          ✕
        </button>
      </header>
      <p v-if="props.message" class="message" data-testid="tutorial-message">{{ props.message }}</p>
      <ol class="steps">
        <li>按 Win，输入「环境变量」，打开「编辑系统环境变量」。</li>
        <li>在「用户变量」或「系统变量」里选中要改的条目，点「编辑」。</li>
        <li>改完逐级点「确定」。已打开的终端不会自动更新，需要重开。</li>
      </ol>
      <p class="hint">
        Patchbay 不会代写注册表，也不提供删除按钮。改动前建议先在原对话框里记下旧值；系统变量需要管理员权限。
      </p>
      <p class="hint">完整说明见 <code>docs/guides/env-vars.md</code>。</p>
      <div class="actions">
        <button type="button" @click="emit('close')">知道了</button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.backdrop {
  position: fixed;
  inset: 0;
  display: grid;
  place-items: center;
  padding: 1rem;
  background: rgb(0 0 0 / 45%);
}

.dialog {
  width: min(32rem, 100%);
  padding: 1.25rem;
  border: thin solid var(--border);
  border-radius: 0.5rem;
  background: var(--bg);
  box-shadow: 0 1rem 3rem rgb(0 0 0 / 25%);
  text-align: left;
}

.dialog-head {
  display: flex;
  gap: 1rem;
  align-items: center;
  justify-content: space-between;
}

.dialog-head h2 {
  margin: 0;
  font-size: 1.1rem;
}

.message {
  padding: 0.5rem 0.75rem;
  border-inline-start: 0.18rem solid var(--accent);
  background: var(--accent-bg);
  font-size: 0.875rem;
}

.steps {
  padding-inline-start: 1.2rem;
  font-size: 0.875rem;
  line-height: 1.8;
}

.hint {
  font-size: 0.8125rem;
  line-height: 1.6;
  color: var(--text);
}

.actions {
  display: flex;
  justify-content: flex-end;
}
</style>
