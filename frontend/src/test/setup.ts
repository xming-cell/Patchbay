/**
 * Node 26 ships an experimental `localStorage` global that shadows jsdom's Storage;
 * reading it back without `--localstorage-file` yields `undefined`, which broke
 * `AiView.spec.ts` on Windows. Restore a plain in-memory Storage (017c T7).
 */
function createStorage(): Storage {
  const values = new Map<string, string>()
  return {
    get length(): number {
      return values.size
    },
    clear(): void {
      values.clear()
    },
    getItem(key: string): string | null {
      return values.get(key) ?? null
    },
    key(index: number): string | null {
      return Array.from(values.keys())[index] ?? null
    },
    removeItem(key: string): void {
      values.delete(key)
    },
    setItem(key: string, value: string): void {
      values.set(key, String(value))
    },
  }
}

for (const name of ['localStorage', 'sessionStorage'] as const) {
  if (typeof window !== 'undefined' && !window[name]) {
    Object.defineProperty(window, name, { configurable: true, value: createStorage() })
  }
}
