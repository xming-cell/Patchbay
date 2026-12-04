<script setup lang="ts">
import { ref } from 'vue'
import { Settings, Sparkles } from 'lucide-vue-next'
import Button from '../components/ui/Button.vue'
import Dialog from '../components/ui/Dialog.vue'
import Field from '../components/ui/Field.vue'

const dialogOpen = ref(false)

const swatches = [
  { name: 'bg', token: '--bg', label: '背景' },
  { name: 'surface', token: '--surface', label: '表面' },
  { name: 'surface-2', token: '--surface-2', label: '表面 2' },
  { name: 'border', token: '--border', label: '边框' },
  { name: 'text', token: '--text', label: '正文' },
  { name: 'text-dim', token: '--text-dim', label: '次要' },
  { name: 'accent', token: '--accent', label: '强调' },
  { name: 'ok', token: '--ok', label: '成功' },
  { name: 'warn', token: '--warn', label: '警告' },
  { name: 'danger', token: '--danger', label: '危险' },
] as const

const typeScale = [
  { className: 'type-xs', label: '12 / 说明', token: '--fs-xs' },
  { className: 'type-sm', label: '13 / 正文', token: '--fs-sm' },
  { className: 'type-base', label: '14 / 强调正文', token: '--fs-base' },
  { className: 'type-lg', label: '16 / 小标题', token: '--fs-lg' },
  { className: 'type-xl', label: '20 / 标题', token: '--fs-xl' },
] as const

const spacing = [
  { name: '1', token: '--sp-1', value: '4' },
  { name: '2', token: '--sp-2', value: '8' },
  { name: '3', token: '--sp-3', value: '12' },
  { name: '4', token: '--sp-4', value: '16' },
  { name: '5', token: '--sp-5', value: '24' },
  { name: '6', token: '--sp-6', value: '32' },
  { name: '7', token: '--sp-7', value: '48' },
] as const

const radii = [
  { name: 'sm', token: '--r-sm', value: '4' },
  { name: 'md', token: '--r-md', value: '6' },
  { name: 'lg', token: '--r-lg', value: '10' },
  { name: 'pill', token: '--r-pill', value: '999' },
] as const

const statuses = [
  { state: 'pass', label: '通过' },
  { state: 'warn', label: '警告' },
  { state: 'fail', label: '失败' },
  { state: 'dim', label: '未测试' },
] as const
</script>

<template>
  <div class="styleguide">
    <header>
      <h1>样式指南</h1>
      <p>006 的设计令牌和基础控件；页面只从这里取值。</p>
    </header>

    <section>
      <h2>颜色</h2>
      <div class="swatch-grid">
        <div v-for="item in swatches" :key="item.token" class="swatch-card">
          <span class="swatch" :class="`swatch-${item.name}`" />
          <span class="swatch-label">{{ item.label }}</span>
          <code>{{ item.token }}</code>
        </div>
      </div>
    </section>

    <section>
      <h2>字号</h2>
      <div class="type-list">
        <p v-for="item in typeScale" :key="item.token" :class="item.className">
          {{ item.label }} <code>{{ item.token }}</code>
        </p>
      </div>
    </section>

    <section>
      <h2>间距</h2>
      <div class="spacing-list">
        <div v-for="item in spacing" :key="item.token" class="spacing-row">
          <span class="spacing-label">{{ item.token }}</span>
          <span class="spacing-bar" :class="`sp-${item.name}`" />
          <span class="spacing-value">{{ item.value }}</span>
        </div>
      </div>
    </section>

    <section>
      <h2>圆角</h2>
      <div class="radius-list">
        <div v-for="item in radii" :key="item.token" class="radius-item">
          <span class="radius-sample" :class="'radius-' + item.name" />
          <code>{{ item.token }}</code>
          <span class="radius-value">{{ item.value }}</span>
        </div>
      </div>
    </section>

    <section>
      <h2>按钮</h2>
      <div class="button-row">
        <Button variant="primary">主要按钮</Button>
        <Button variant="ghost">次要按钮</Button>
        <Button variant="danger">危险按钮</Button>
        <Button variant="primary" disabled>禁用</Button>
        <Button size="icon" variant="ghost" title="设置" aria-label="设置">
          <Settings :size="16" />
        </Button>
        <Button size="icon" variant="ghost" title="更多" aria-label="更多">
          <Sparkles :size="16" />
        </Button>
      </div>
    </section>

    <section>
      <h2>字段</h2>
      <div class="field-row">
        <Field label="名称" hint="例如 公司网关" for-id="sg-name">
          <input id="sg-name" class="sg-input" value="Claude Code" />
        </Field>
        <Field label="Base URL" error="地址不能为空" for-id="sg-url">
          <input id="sg-url" class="sg-input" value="" aria-invalid="true" />
        </Field>
      </div>
    </section>

    <section>
      <h2>状态点</h2>
      <div class="status-row">
        <span v-for="status in statuses" :key="status.state" class="status-item">
          <span class="status-dot" :data-state="status.state" />
          {{ status.label }}
        </span>
      </div>
    </section>

    <section>
      <h2>图标</h2>
      <div class="icon-row">
        <span class="icon-item"><Settings :size="16" /> 16</span>
        <span class="icon-item"><Settings :size="20" /> 20</span>
      </div>
    </section>

    <section>
      <h2>对话框</h2>
      <Button variant="primary" @click="dialogOpen = true">打开示例</Button>
      <Dialog
        :open="dialogOpen"
        variant="center"
        size="center"
        title="Dialog 示例"
        @close="dialogOpen = false"
      >
        <p>居中对话框用于确认和短表单；右侧抽屉用于配置和历史。</p>
        <template #footer>
          <Button variant="primary" @click="dialogOpen = false">知道了</Button>
        </template>
      </Dialog>
    </section>
  </div>
</template>

<style scoped>
.styleguide {
  display: flex;
  flex-direction: column;
  gap: var(--sp-6);
  max-inline-size: 64rem;
  padding: var(--sp-5);
}

.styleguide header {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
}

.styleguide h1 {
  font-size: var(--fs-xl);
}

.styleguide header p,
.styleguide h2 {
  color: var(--text-dim);
}

.styleguide section {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
}

.styleguide h2 {
  font-size: var(--fs-lg);
  color: var(--text);
}

.swatch-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(8rem, 1fr));
  gap: var(--sp-3);
}

.swatch-card {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
  padding: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface);
}

.swatch {
  block-size: var(--sp-6);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
}

.swatch-bg {
  background: var(--bg);
}

.swatch-surface {
  background: var(--surface);
}

.swatch-surface-2 {
  background: var(--surface-2);
}

.swatch-border {
  background: var(--border);
}

.swatch-text {
  background: var(--text);
}

.swatch-text-dim {
  background: var(--text-dim);
}

.swatch-accent {
  background: var(--accent);
}

.swatch-ok {
  background: var(--ok);
}

.swatch-warn {
  background: var(--warn);
}

.swatch-danger {
  background: var(--danger);
}

.swatch-label {
  font-size: var(--fs-sm);
}

.swatch-card code,
.type-list code {
  color: var(--text-dim);
  font-family: var(--mono);
  font-size: var(--fs-xs);
}

.type-list {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}

.type-xs {
  font-size: var(--fs-xs);
}

.type-sm {
  font-size: var(--fs-sm);
}

.type-base {
  font-size: var(--fs-base);
}

.type-lg {
  font-size: var(--fs-lg);
}

.type-xl {
  font-size: var(--fs-xl);
}

.spacing-list {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}

.spacing-row {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
}

.spacing-label {
  inline-size: 6rem;
  color: var(--text-dim);
  font-family: var(--mono);
  font-size: var(--fs-xs);
}

.spacing-bar {
  block-size: var(--sp-2);
  border-radius: var(--r-sm);
  background: var(--accent);
}

.sp-1 {
  inline-size: var(--sp-1);
}

.sp-2 {
  inline-size: var(--sp-2);
}

.sp-3 {
  inline-size: var(--sp-3);
}

.sp-4 {
  inline-size: var(--sp-4);
}

.sp-5 {
  inline-size: var(--sp-5);
}

.sp-6 {
  inline-size: var(--sp-6);
}

.sp-7 {
  inline-size: var(--sp-7);
}

.spacing-value {
  color: var(--text-dim);
  font-family: var(--mono);
  font-size: var(--fs-xs);
}

.radius-list {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-5);
}

.radius-item {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
  align-items: flex-start;
}

.radius-sample {
  inline-size: var(--sp-6);
  block-size: var(--sp-6);
  border: var(--bw) solid var(--accent-border);
  background: var(--accent-bg);
}

.radius-sm {
  border-radius: var(--r-sm);
}

.radius-md {
  border-radius: var(--r-md);
}

.radius-lg {
  border-radius: var(--r-lg);
}

.radius-pill {
  border-radius: var(--r-pill);
}

.radius-value {
  color: var(--text-dim);
  font-size: var(--fs-xs);
}

.button-row,
.status-row,
.icon-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-3);
}

.field-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr));
  gap: var(--sp-4);
}

.sg-input {
  inline-size: 100%;
  block-size: var(--control-h);
  padding-inline: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-sm);
  background: var(--surface-2);
  color: var(--text);
}

.status-item,
.icon-item {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-2);
  color: var(--text-dim);
  font-size: var(--fs-sm);
}

.icon-item {
  padding: var(--sp-2);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface);
  color: var(--text);
}
</style>
