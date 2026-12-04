import { afterEach, describe, expect, it, vi } from 'vitest'
import { streamTurn } from '../api/chat'

function sseResponse(chunks: string[]): Response {
  const encoder = new TextEncoder()
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) {
        controller.enqueue(encoder.encode(chunk))
      }
      controller.close()
    },
  })
  return { ok: true, status: 200, body } as unknown as Response
}

function errorResponse(status: number, code: string): Response {
  return {
    ok: false,
    status,
    json: () => Promise.resolve({ code, message: 'nope' }),
  } as unknown as Response
}

async function collect(chunks: string[], status = 200) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => (status === 200 ? sseResponse(chunks) : errorResponse(status, 'unauthorized'))),
  )
  const events = []
  for await (const event of streamTurn('s1', 'hello')) {
    events.push(event)
  }
  return events
}

describe('streamTurn', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('parses CRLF frames split across chunks and skips malformed frames', async () => {
    const events = await collect([
      'event: delta\r\ndata: {"type":"assistant_delta","seq":1,"text":"你"}\r\n\r\n',
      'data: {"type":"turn_end","seq":2,"reason":"completed"}\n\ndata: {broken}\n\n',
    ])

    expect(events).toHaveLength(2)
    expect(events[0]).toMatchObject({ type: 'assistant_delta', text: '你' })
    expect(events[1]).toMatchObject({ type: 'turn_end', reason: 'completed' })
  })

  it('cancels the response body when the consumer stops early', async () => {
    let cancelled = false
    const encoder = new TextEncoder()
    const body = new ReadableStream<Uint8Array>({
      start(controller) {
        controller.enqueue(
          encoder.encode('data: {"type":"assistant_delta","seq":1,"text":"你"}\n\n'),
        )
      },
      cancel() {
        cancelled = true
      },
    })
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({ ok: true, status: 200, body }) as unknown as Response),
    )

    const iterator = streamTurn('s1', 'hello')
    const first = await iterator.next()
    expect(first.value).toMatchObject({ type: 'assistant_delta', text: '你' })
    await iterator.return(undefined)

    expect(cancelled).toBe(true)
  })

  it('throws an ApiError for a non-ok response', async () => {
    await expect(collect([], 401)).rejects.toMatchObject({
      code: 'unauthorized',
      status: 401,
    })
  })
})
