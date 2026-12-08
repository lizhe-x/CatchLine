import assert from 'node:assert/strict'
import { test } from 'node:test'
import { SonioxClient, type AudioSource } from '@soniox/client'

// Soniox refuses a connection whose key is only in the config message from
// 2027-01-15 (docs.soniox.com/authentication/migrate-websocket-authentication).
// The SDK owns the socket, so this pins what the installed version puts on the
// wire for the same call web/src/captioner.ts makes.

class FakeWebSocket extends EventTarget {
  static opened: FakeWebSocket[] = []
  static readonly OPEN = 1
  readonly OPEN = 1
  readyState = 0
  binaryType = 'blob'
  bufferedAmount = 0
  readonly sent: unknown[] = []
  readonly url: string
  readonly protocols: unknown
  constructor(url: string, protocols?: unknown) {
    super()
    this.url = url
    this.protocols = protocols
    FakeWebSocket.opened.push(this)
    setTimeout(() => {
      this.readyState = 1
      this.dispatchEvent(new Event('open'))
    })
  }
  send(data: unknown): void {
    this.sent.push(data)
  }
  close(): void {
    this.readyState = 3
  }
}

test('the temporary key goes in the protocols list, not in the config message', async () => {
  const realWebSocket = globalThis.WebSocket
  globalThis.WebSocket = FakeWebSocket as unknown as typeof WebSocket
  try {
    const client = new SonioxClient({ api_key: async () => 'snx_temp_abc' })
    const source: AudioSource = { start: async () => {}, stop: () => {} }
    const recording = client.realtime.record({
      source,
      audio_format: 'pcm_s16le',
      sample_rate: 16_000,
      num_channels: 1,
      model: 'stt-rt-v5',
      language_hints: ['en'],
      enable_endpoint_detection: true,
      enable_language_identification: true,
      translation: { type: 'one_way', target_language: 'zh' },
    })
    recording.on('error', () => {})
    const deadline = Date.now() + 2000
    while (!FakeWebSocket.opened[0]?.sent.length && Date.now() < deadline) await new Promise((r) => setTimeout(r, 5))
    recording.cancel()

    const socket = FakeWebSocket.opened[0]
    assert.ok(socket, 'the SDK opened a WebSocket')
    assert.equal(socket.url, 'wss://stt-rt.soniox.com/transcribe-websocket')
    assert.deepEqual(socket.protocols, ['soniox-api-key', 'snx_temp_abc'])

    const config = JSON.parse(String(socket.sent[0])) as Record<string, unknown>
    assert.equal('api_key' in config, false)
    assert.equal(JSON.stringify(config).includes('snx_temp_abc'), false)
    assert.deepEqual(config, {
      model: 'stt-rt-v5',
      audio_format: 'pcm_s16le',
      sample_rate: 16_000,
      num_channels: 1,
      language_hints: ['en'],
      enable_endpoint_detection: true,
      enable_language_identification: true,
      translation: { type: 'one_way', target_language: 'zh' },
    })
  } finally {
    globalThis.WebSocket = realWebSocket
  }
})
