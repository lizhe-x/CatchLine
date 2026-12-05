// Website "Try it" endpoint (websiteDemo.ts) with a fake Turnstile, a fake Soniox and a fake
// DynamoDB (an in-memory table that follows the conditional ADD the real counter sends).
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { ConditionalCheckFailedException } from '@aws-sdk/client-dynamodb'
import type { UpdateCommand } from '@aws-sdk/lib-dynamodb'
import type { APIGatewayProxyEventV2, APIGatewayProxyStructuredResultV2 } from 'aws-lambda'
import { createDemoHandler, hashIp, type DemoConfig, type TurnstileResult } from '../src/websiteDemo.ts'
import { dynamoCounter } from '../src/websiteDemoCounter.ts'

const ORIGIN = 'https://catchlineapp.com'
const config: DemoConfig = {
  allowedOrigin: ORIGIN,
  turnstileHostname: 'catchlineapp.com',
  perIpDaily: 3,
  siteDaily: 300,
  maxSeconds: 15,
  keyExpiresSeconds: 60,
}

/** In-memory DynamoDB: just enough of UpdateItem for the two expressions dynamoCounter uses. */
class FakeDynamo {
  items = new Map<string, { n: number; ttl?: number }>()
  async send(cmd: UpdateCommand) {
    const i = cmd.input
    const pk = (i.Key as { pk: string }).pk
    const v = i.ExpressionAttributeValues as Record<string, number>
    const item = this.items.get(pk)
    if (':one' in v) {
      if (item && item.n >= v[':limit']) {
        throw new ConditionalCheckFailedException({ message: 'full', $metadata: {} })
      }
      const next = { n: (item?.n ?? 0) + 1, ttl: item?.ttl ?? v[':ttl'] }
      this.items.set(pk, next)
      return { Attributes: { n: next.n, ttl: next.ttl } }
    }
    if (!item || item.n <= 0) throw new ConditionalCheckFailedException({ message: 'zero', $metadata: {} })
    item.n += v[':minus']
    return {}
  }
}

function setup(opts: { turnstile?: TurnstileResult | Error; soniox?: Error; config?: Partial<DemoConfig> } = {}) {
  const db = new FakeDynamo()
  const logs: Record<string, unknown>[] = []
  const minted: { ref: string; maxSeconds: number; expiresIn: number }[] = []
  const verified: { token: string; ip: string }[] = []
  const handler = createDemoHandler({
    config: { ...config, ...opts.config },
    async verifyTurnstile(token, ip) {
      verified.push({ token, ip })
      const t = opts.turnstile ?? { success: true, hostname: 'catchlineapp.com', action: 'try-demo' }
      if (t instanceof Error) throw t
      return t
    },
    ipHashKey: async () => 'fake-turnstile-secret',
    async mintKey(ref, maxSeconds, expiresIn) {
      if (opts.soniox) throw opts.soniox
      minted.push({ ref, maxSeconds, expiresIn })
      return { apiKey: `temp-${minted.length}`, expiresAt: '2026-12-05T12:01:00Z' }
    },
    counter: dynamoCounter(db, 'table'),
    now: () => new Date('2026-12-05T12:00:00Z'),
    log: (f) => logs.push(f),
  })
  const call = async (o: { ip?: string; origin?: string; body?: unknown; method?: string } = {}) => {
    const event = {
      headers: { origin: o.origin ?? ORIGIN, 'content-type': 'application/json' },
      body: o.body === undefined ? JSON.stringify({ token: 'tok' }) : typeof o.body === 'string' ? o.body : JSON.stringify(o.body),
      isBase64Encoded: false,
      requestContext: { requestId: 'r1', http: { method: o.method ?? 'POST', sourceIp: o.ip ?? '203.0.113.7' } },
    } as unknown as APIGatewayProxyEventV2
    const res = (await handler(event)) as APIGatewayProxyStructuredResultV2
    return { status: res.statusCode, body: JSON.parse(res.body as string) as Record<string, unknown> }
  }
  return { call, db, logs, minted, verified }
}

test('issues a 15-second, short-lived key and says where to connect', async () => {
  const s = setup()
  const r = await s.call()
  assert.equal(r.status, 200)
  assert.equal(r.body.apiKey, 'temp-1')
  assert.equal(r.body.websocketUrl, 'wss://stt-rt.soniox.com/transcribe-websocket')
  assert.equal(r.body.maxSeconds, 15)
  assert.equal(r.body.remainingToday, 2)
  assert.deepEqual(s.minted[0].maxSeconds, 15)
  assert.deepEqual(s.minted[0].expiresIn, 60)
  assert.deepEqual(s.verified, [{ token: 'tok', ip: '203.0.113.7' }])
  assert.equal(s.logs.at(-1)?.outcome, 'issued')
})

test('per-IP limit: the 4th try from one IP on one day is refused; another IP still works', async () => {
  const s = setup()
  for (let i = 0; i < 3; i++) assert.equal((await s.call()).status, 200)
  const r = await s.call()
  assert.equal(r.status, 429)
  assert.equal(r.body.error, 'ip_daily_limit')
  assert.equal(s.minted.length, 3)
  assert.equal((await s.call({ ip: '198.51.100.9' })).status, 200)
  // the refused try did not use up the site-wide count
  assert.equal(s.db.items.get('site#2026-12-05')?.n, 4)
})

test('site-wide limit: refused once the day is full, and the IP gets its try back', async () => {
  const s = setup({ config: { siteDaily: 2 } })
  assert.equal((await s.call({ ip: '10.0.0.1' })).status, 200)
  assert.equal((await s.call({ ip: '10.0.0.2' })).status, 200)
  const r = await s.call({ ip: '10.0.0.3' })
  assert.equal(r.status, 429)
  assert.equal(r.body.error, 'site_daily_limit')
  assert.equal(s.minted.length, 2)
  const ipKey = `ip#${hashIp('10.0.0.3', 'fake-turnstile-secret')}#2026-12-05`
  assert.equal(s.db.items.get(ipKey)?.n, 0)
  assert.equal(s.logs.at(-1)?.reason, 'site_limit')
})

test('siteDaily 0 switches the demo off', async () => {
  const s = setup({ config: { siteDaily: 0 } })
  const r = await s.call()
  assert.equal(r.body.error, 'site_daily_limit')
  assert.equal(s.minted.length, 0)
})

test('failed Turnstile: no count taken, no key', async () => {
  const s = setup({ turnstile: { success: false, 'error-codes': ['invalid-input-response'] } })
  const r = await s.call()
  assert.equal(r.status, 403)
  assert.equal(r.body.error, 'verification_failed')
  assert.equal(s.db.items.size, 0)
  assert.equal(s.minted.length, 0)
})

test('Turnstile token from another site or another widget is refused', async () => {
  const other = setup({ turnstile: { success: true, hostname: 'evil.example', action: 'try-demo' } })
  assert.equal((await other.call()).body.error, 'verification_failed')
  assert.equal(other.logs.at(-1)?.reason, 'hostname')
  const action = setup({ turnstile: { success: true, hostname: 'catchlineapp.com', action: 'login' } })
  assert.equal((await action.call()).body.error, 'verification_failed')
  assert.equal(action.minted.length, 0)
})

test('siteverify unreachable: 503, nothing counted', async () => {
  const s = setup({ turnstile: new Error('timeout') })
  const r = await s.call()
  assert.equal(r.status, 503)
  assert.equal(r.body.error, 'verification_unavailable')
  assert.equal(s.db.items.size, 0)
})

test('wrong origin, missing token, wrong method', async () => {
  const s = setup()
  assert.deepEqual(await s.call({ origin: 'https://evil.example' }), { status: 403, body: { error: 'origin_not_allowed' } })
  assert.deepEqual(await s.call({ body: {} }), { status: 400, body: { error: 'bad_request' } })
  assert.deepEqual(await s.call({ body: 'not json' }), { status: 400, body: { error: 'bad_request' } })
  assert.deepEqual(await s.call({ method: 'GET' }), { status: 405, body: { error: 'method_not_allowed' } })
  assert.equal(s.verified.length, 0)
})

test('Soniox failure: 502 and both counts are given back', async () => {
  const s = setup({ soniox: Object.assign(new Error('Soniox temporary key request failed: 500'), { status: 500 }) })
  const r = await s.call()
  assert.equal(r.status, 502)
  assert.equal(r.body.error, 'upstream_error')
  assert.equal(s.db.items.get('site#2026-12-05')?.n, 0)
})

test('no raw IP and no key in the logs or the database', async () => {
  const s = setup()
  await s.call()
  await s.call({ origin: 'https://evil.example' })
  const dump = JSON.stringify(s.logs) + JSON.stringify([...s.db.items.keys()])
  assert.ok(!dump.includes('203.0.113.7'))
  assert.ok(!dump.includes('temp-1'))
  // counters expire two days later (DynamoDB TTL)
  assert.equal(s.db.items.get('site#2026-12-05')?.ttl, Date.parse('2026-12-07T12:00:00Z') / 1000)
})
