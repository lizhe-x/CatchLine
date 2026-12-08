// Face-to-face speech keys: the Soniox request (fake fetch) and the allowance gate.
import assert from 'node:assert/strict'
import { afterEach, test } from 'node:test'
import { mintTemporaryKey, mintTtsKey, SonioxError, TTS_KEY_EXPIRES_SECONDS, TTS_MAX_SESSION_SECONDS } from '../src/soniox.ts'
import { issueTtsKey } from '../src/ttsKey.ts'

const realFetch = globalThis.fetch
afterEach(() => {
  globalThis.fetch = realFetch
})

function fakeFetch(status = 200, reply: unknown = { api_key: 'temp:abc', expires_at: '2026-12-06T12:01:00Z' }) {
  const calls: { url: string; headers: Record<string, string>; body: Record<string, unknown> }[] = []
  globalThis.fetch = (async (url: string, init: RequestInit) => {
    calls.push({ url, headers: init.headers as Record<string, string>, body: JSON.parse(init.body as string) })
    return new Response(typeof reply === 'string' ? reply : JSON.stringify(reply), { status })
  }) as typeof fetch
  return calls
}

test('mintTtsKey asks Soniox for a single-use tts_rt key', async () => {
  const calls = fakeFetch()
  const key = await mintTtsKey('long-lived', 'user-1')
  assert.deepEqual(key, { apiKey: 'temp:abc', expiresAt: '2026-12-06T12:01:00Z' })
  assert.equal(calls.length, 1)
  assert.equal(calls[0].url, 'https://api.soniox.com/v1/auth/temporary-api-key')
  assert.equal(calls[0].headers.Authorization, 'Bearer long-lived')
  assert.deepEqual(calls[0].body, {
    usage_type: 'tts_rt',
    expires_in_seconds: TTS_KEY_EXPIRES_SECONDS,
    single_use: true,
    max_session_duration_seconds: TTS_MAX_SESSION_SECONDS,
    client_reference_id: 'user-1',
  })
})

test('caption keys are unchanged: transcribe_websocket with the lease cap', async () => {
  const calls = fakeFetch()
  await mintTemporaryKey('long-lived', 'user-1', 600)
  assert.deepEqual(calls[0].body, {
    usage_type: 'transcribe_websocket',
    expires_in_seconds: 120,
    single_use: true,
    max_session_duration_seconds: 600,
    client_reference_id: 'user-1',
  })
})

test('a Soniox failure surfaces as SonioxError without the key', async () => {
  fakeFetch(401, 'bad key long-lived')
  await assert.rejects(mintTtsKey('long-lived', 'user-1'), (err: unknown) => {
    assert.ok(err instanceof SonioxError)
    assert.equal(err.status, 401)
    return true
  })
})

test('issueTtsKey hands out a key while allowance is left', async () => {
  let minted = 0
  const result = await issueTtsKey({
    remainingSeconds: async () => 42,
    mintKey: async () => {
      minted++
      return { apiKey: 'temp:tts', expiresAt: 'soon' }
    },
  })
  assert.deepEqual(result, { status: 200, body: { apiKey: 'temp:tts', expiresAt: 'soon' } })
  assert.equal(minted, 1)
})

test('issueTtsKey refuses once the allowance is used up, without calling Soniox', async () => {
  for (const left of [0, -5]) {
    let minted = 0
    const result = await issueTtsKey({
      remainingSeconds: async () => left,
      mintKey: async () => {
        minted++
        return { apiKey: 'x', expiresAt: 'y' }
      },
    })
    assert.deepEqual(result, { status: 402, body: { error: 'quota_exhausted' } })
    assert.equal(minted, 0)
  }
})
