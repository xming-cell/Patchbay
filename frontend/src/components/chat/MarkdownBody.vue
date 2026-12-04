<script setup lang="ts">
import { computed } from 'vue'
import DOMPurify from 'dompurify'
import { marked } from 'marked'

const props = defineProps<{ text: string }>()

function render(text: string): string {
  const raw = marked.parse(text, { async: false, gfm: true, breaks: true })
  const source = typeof raw === 'string' ? raw : ''
  const clean = DOMPurify.sanitize(source, {
    FORBID_TAGS: ['script', 'style', 'iframe', 'object', 'embed', 'form'],
    FORBID_ATTR: ['style'],
  })
  if (typeof document === 'undefined') {
    return clean
  }
  const holder = document.createElement('div')
  holder.innerHTML = clean
  holder.querySelectorAll('a').forEach((link) => {
    link.setAttribute('target', '_blank')
    link.setAttribute('rel', 'noopener noreferrer')
  })
  return holder.innerHTML
}

const html = computed(() => render(props.text))
</script>

<template>
  <div class="markdown" v-html="html" />
</template>

<style scoped>
.markdown {
  line-height: 1.65;
  overflow-wrap: anywhere;
}

.markdown :deep(p) {
  margin-block: 0 var(--sp-2);
}

.markdown :deep(p:last-child) {
  margin-block-end: 0;
}

.markdown :deep(h1),
.markdown :deep(h2),
.markdown :deep(h3) {
  margin-block: var(--sp-3) var(--sp-2);
  line-height: 1.3;
}

.markdown :deep(h1) {
  font-size: var(--fs-lg);
}

.markdown :deep(h2),
.markdown :deep(h3) {
  font-size: var(--fs-base);
}

.markdown :deep(ul),
.markdown :deep(ol) {
  margin-block: 0 var(--sp-2);
  padding-inline-start: var(--sp-5);
}

.markdown :deep(li + li) {
  margin-block-start: var(--sp-1);
}

.markdown :deep(code) {
  padding: 0.0625rem 0.25rem;
  border-radius: var(--r-sm);
  background: var(--code-bg);
  font-family: var(--font-mono);
  font-size: 0.92em;
}

.markdown :deep(pre) {
  margin-block: 0 var(--sp-2);
  padding: var(--sp-3);
  border: var(--bw) solid var(--border);
  border-radius: var(--r-md);
  background: var(--code-bg);
  overflow: auto;
}

.markdown :deep(pre code) {
  padding: 0;
  background: transparent;
}

.markdown :deep(a) {
  color: var(--accent);
  text-decoration: underline;
  text-underline-offset: 0.125rem;
}

.markdown :deep(blockquote) {
  margin: 0 0 var(--sp-2);
  padding-inline-start: var(--sp-3);
  border-inline-start: calc(var(--bw) * 2) solid var(--border-strong);
  color: var(--text-dim);
}

.markdown :deep(table) {
  border-collapse: collapse;
  margin-block-end: var(--sp-2);
}

.markdown :deep(th),
.markdown :deep(td) {
  padding: var(--sp-1) var(--sp-2);
  border: var(--bw) solid var(--border);
}
</style>
