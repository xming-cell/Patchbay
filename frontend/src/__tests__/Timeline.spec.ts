import { describe, expect, it } from 'vitest'

import type { ChatMessage, ThinkingItem, ToolItem } from '../stores/chatEvents'
import { buildTimeline } from '../utils/timeline'

function user(id: string, text: string): ChatMessage {
  return { kind: 'message', id, role: 'user', text }
}

function say(id: string, text: string): ChatMessage {
  return { kind: 'message', id, role: 'assistant', text }
}

function think(id: string, text: string): ThinkingItem {
  return { kind: 'thinking', id, text }
}

function tool(id: string, name: string): ToolItem {
  return {
    kind: 'tool',
    id,
    call: {
      id: 'call-' + id,
      toolUseId: 'tu-' + id,
      name,
      input: {},
      result: 'ok',
      isError: false,
      running: false,
    },
  }
}

describe('buildTimeline', () => {
  it('keeps only the last assistant text as the answer', () => {
    const items = [user('u1', 'hi'), think('t1', 'hmm'), say('a1', '先看'), tool('k1', 'Read'), say('a2', '结论')]
    const [first, segment] = buildTimeline(items, { live: false })

    expect(first).toMatchObject({ kind: 'user', text: 'hi' })
    expect(segment).toMatchObject({ kind: 'segment', id: 'seg-t1', live: false })
    if (segment?.kind !== 'segment') {
      throw new Error('expected a segment')
    }
    expect(segment.answer).toMatchObject({ id: 'a2', text: '结论' })
    expect(segment.trace.map((item) => item.id)).toEqual(['t1', 'a1', 'k1'])
  })

  it('renders everything in order while the turn is live', () => {
    const items = [user('u1', 'hi'), say('a1', '先看'), tool('k1', 'Read'), say('a2', '结论')]
    const [, segment] = buildTimeline(items, { live: true })

    if (segment?.kind !== 'segment') {
      throw new Error('expected a segment')
    }
    expect(segment.live).toBe(true)
    expect(segment.answer).toBeNull()
    expect(segment.trace.map((item) => item.id)).toEqual(['a1', 'k1', 'a2'])
  })

  it('splits segments per user message and only the last one can be live', () => {
    const items = [user('u1', 'one'), say('a1', '答一'), user('u2', 'two'), think('t2', '想'), say('a2', '答二')]
    const entries = buildTimeline(items, { live: true })

    expect(entries.map((entry) => entry.kind)).toEqual(['user', 'segment', 'user', 'segment'])
    const [finished, active] = entries.filter((entry) => entry.kind === 'segment')
    if (finished?.kind !== 'segment' || active?.kind !== 'segment') {
      throw new Error('expected two segments')
    }
    expect(finished.live).toBe(false)
    expect(finished.answer?.text).toBe('答一')
    expect(active.live).toBe(true)
    expect(active.answer).toBeNull()
  })

  it('keeps a thinking-only segment as trace without an answer', () => {
    const entries = buildTimeline([user('u1', 'hi'), think('t1', '想')], { live: false })
    const segment = entries[1]

    if (segment?.kind !== 'segment') {
      throw new Error('expected a segment')
    }
    expect(segment.answer).toBeNull()
    expect(segment.trace).toHaveLength(1)
  })

  it('keeps tool-only segments collapsed with no answer', () => {
    const entries = buildTimeline([user('u1', 'hi'), tool('k1', 'Bash'), tool('k2', 'Read')], { live: false })
    const segment = entries[1]

    if (segment?.kind !== 'segment') {
      throw new Error('expected a segment')
    }
    expect(segment.answer).toBeNull()
    expect(segment.trace).toHaveLength(2)
  })

  it('returns no entries for an empty transcript', () => {
    expect(buildTimeline([], { live: false })).toEqual([])
  })
})
