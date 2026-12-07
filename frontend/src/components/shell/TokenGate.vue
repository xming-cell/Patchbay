<script setup lang="ts">
import { ref } from 'vue'

import { setLocalToken } from '../../api/profiles'

const emit = defineEmits<{ unlock: [] }>()

const token = ref('')
const error = ref('')

function submit(): void {
  const trimmed = token.value.trim()
  if (!trimmed) {
    error.value = '请粘贴后端 runtime.json 里的 token'
    return
  }
  error.value = ''
  setLocalToken(trimmed)
  emit('unlock')
}
</script>

<template>
  <section class="gate" data-testid="token-gate">
    <form class="card" @submit.prevent="submit">
      <h2>需要本地访问令牌</h2>
      <p class="hint">后端每次启动都会重新生成 token，写在这个文件里：</p>
      <ul class="paths">
        <li>Windows：<code>%LOCALAPPDATA%\patchbay\runtime.json</code></li>
        <li>Linux / WSL：<code>~/.local/share/patchbay/runtime.json</code></li>
      </ul>
      <p class="hint">复制 <code>token</code> 字段的值，粘到下面。也可以直接用 launcher 打开的地址（形如 <code>#token=…</code>）。</p>
      <label class="label" for="token-input">粘贴 token</label>
      <input
        id="token-input"
        v-model="token"
        type="password"
        autocomplete="off"
        spellcheck="false"
        data-testid="token-input"
      />
      <p v-if="error" class="error" data-testid="token-gate-error">{{ error }}</p>
      <button type="button" class="submit" data-testid="token-submit" @click="submit">保存并继续</button>
    </form>
  </section>
</template>

<style scoped>
.gate {
  display: grid;
  place-items: center;
  padding: var(--sp-6);
  min-block-size: 100%;
}

.card {
  display: grid;
  gap: var(--sp-3);
  inline-size: min(100%, 34rem);
  padding: var(--sp-5);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-lg);
  background: var(--surface);
}

h2 {
  margin: 0;
  font-size: var(--fs-lg);
}

.hint {
  margin: 0;
  color: var(--text-dim);
  font-size: var(--fs-sm);
  line-height: 1.6;
}

.paths {
  margin: 0;
  padding-inline-start: var(--sp-5);
  color: var(--text-dim);
  font-size: var(--fs-sm);
  line-height: 1.8;
}

code {
  font-family: var(--font-mono, monospace);
  color: var(--text);
}

.label {
  font-size: var(--fs-sm);
  color: var(--text-dim);
}

input {
  block-size: var(--control-h);
  padding-inline: var(--sp-3);
  border: var(--bw) solid var(--border-strong);
  border-radius: var(--r-sm);
  background: var(--bg);
  color: var(--text);
  font-size: var(--fs-sm);
}

input:focus-visible {
  outline: var(--bw) solid var(--accent);
  outline-offset: var(--bw);
}

.error {
  margin: 0;
  color: var(--danger);
  font-size: var(--fs-sm);
}

.submit {
  justify-self: start;
  block-size: var(--control-h);
  padding-inline: var(--sp-4);
  border: var(--bw) solid var(--accent);
  border-radius: var(--r-sm);
  background: var(--accent);
  color: var(--bg);
  font-size: var(--fs-sm);
  cursor: pointer;
}
</style>
