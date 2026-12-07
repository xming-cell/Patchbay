/**
 * Global "the backend rejected our token" signal (017c T5).
 *
 * Kept in its own module so `client.ts` can raise it without importing the token
 * store, and so any shell component can watch it without polling.
 */
let unauthorized = false
const listeners = new Set<(value: boolean) => void>()

export function isUnauthorized(): boolean {
  return unauthorized
}

export function markUnauthorized(): void {
  setUnauthorized(true)
}

export function clearUnauthorized(): void {
  setUnauthorized(false)
}

/** Notify callers when the flag flips; returns an unsubscribe function. */
export function onUnauthorizedChange(listener: (value: boolean) => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

function setUnauthorized(next: boolean): void {
  if (unauthorized === next) {
    return
  }
  unauthorized = next
  for (const listener of listeners) {
    listener(next)
  }
}
