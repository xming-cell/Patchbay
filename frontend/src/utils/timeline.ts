import type { ChatMessage, TranscriptItem } from '../stores/chatEvents'

export interface TimelineUserEntry {
  kind: 'user'
  id: string
  text: string
}

export interface TimelineSegment {
  kind: 'segment'
  id: string
  items: TranscriptItem[]
  trace: TranscriptItem[]
  answer: ChatMessage | null
  live: boolean
}

export type TimelineEntry = TimelineUserEntry | TimelineSegment

function isAnswer(item: TranscriptItem): item is ChatMessage {
  return item.kind === 'message' && item.role === 'assistant' && item.text.trim().length > 0
}

function lastAnswer(items: TranscriptItem[]): ChatMessage | null {
  for (let index = items.length - 1; index >= 0; index -= 1) {
    const item = items[index]
    if (item !== undefined && isAnswer(item)) {
      return item
    }
  }
  return null
}

/**
 * Split a transcript into one entry per user message plus the assistant segment
 * that follows it. A finished segment keeps only its last assistant text as the
 * answer; every other item becomes the collapsible trace.
 */
export function buildTimeline(
  items: TranscriptItem[],
  options: { live: boolean },
): TimelineEntry[] {
  const entries: TimelineEntry[] = []
  let bucket: TranscriptItem[] = []

  const flush = (live: boolean): void => {
    if (bucket.length === 0) {
      return
    }
    const segmentItems = bucket
    bucket = []
    const answer = live ? null : lastAnswer(segmentItems)
    const trace =
      answer === null ? segmentItems : segmentItems.filter((item) => item.id !== answer.id)
    entries.push({
      kind: 'segment',
      id: 'seg-' + (segmentItems[0]?.id ?? 'empty'),
      items: segmentItems,
      trace,
      answer,
      live,
    })
  }

  for (const item of items) {
    if (item.kind === 'message' && item.role === 'user') {
      flush(false)
      entries.push({ kind: 'user', id: item.id, text: item.text })
      continue
    }
    bucket.push(item)
  }
  flush(options.live)
  return entries
}
