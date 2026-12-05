// "Try it" on catchlineapp.com: up to 15 seconds of real captions and translation
// for a visitor, without an account. Stack CatchlineWebsiteDemo, website/README.md.
//
// Gates, in order (each one is cheaper than the next):
//   1. Origin must be https://catchlineapp.com (the Function URL's CORS says the same).
//   2. Cloudflare Turnstile token, checked at siteverify: success, our hostname, our action.
//   3. Per-IP daily count (the IP is stored only as an HMAC), then the site-wide daily count.
//   4. Only then a Soniox temporary key: single use, expires in a minute, and the stream it
//      opens is cut by Soniox after maxSeconds.
// Daily speech ceiling = siteDaily x maxSeconds (600 x 15 s = 150 minutes by default).
//
// Everything that talks to the outside is injected, so the tests run with fakes.
import { createHmac } from 'node:crypto'
import type { APIGatewayProxyEventV2, APIGatewayProxyResultV2 } from 'aws-lambda'
import type { TemporaryKey } from './soniox.ts'

export const SONIOX_WEBSOCKET_URL = 'wss://stt-rt.soniox.com/transcribe-websocket'
/** Same real-time model as the web app (web/src/captioner.ts). */
export const SONIOX_MODEL = 'stt-rt-v5'
/** Action name the page gives Turnstile; siteverify echoes it back. */
export const TURNSTILE_ACTION = 'try-demo'

export interface DemoConfig {
  allowedOrigin: string // https://catchlineapp.com
  turnstileHostname: string // catchlineapp.com
  perIpDaily: number
  siteDaily: number
  maxSeconds: number
  keyExpiresSeconds: number
}

export interface TurnstileResult {
  success: boolean
  hostname?: string
  action?: string
  'error-codes'?: string[]
}

/** Counters that expire on their own (DynamoDB TTL in production). */
export interface Counter {
  /** Adds one unless the count already reached `limit`. Returns the new count, or null when full. */
  take(key: string, limit: number, expiresAtEpochSeconds: number): Promise<number | null>
  /** Gives one back (the request failed after taking it). */
  release(key: string): Promise<void>
}

export interface DemoDeps {
  config: DemoConfig
  verifyTurnstile(token: string, remoteIp: string): Promise<TurnstileResult>
  /** Secret used to hash IPs; the Turnstile secret, so there is no second secret to manage. */
  ipHashKey(): Promise<string>
  mintKey(clientReferenceId: string, maxSeconds: number, expiresInSeconds: number): Promise<TemporaryKey>
  counter: Counter
  now(): Date
  log(fields: Record<string, unknown>): void
}

export type DemoError =
  | 'method_not_allowed'
  | 'origin_not_allowed'
  | 'bad_request'
  | 'verification_failed'
  | 'verification_unavailable'
  | 'ip_daily_limit'
  | 'site_daily_limit'
  | 'upstream_error'
  | 'internal_error'

const STATUS: Record<DemoError, number> = {
  method_not_allowed: 405,
  origin_not_allowed: 403,
  bad_request: 400,
  verification_failed: 403,
  verification_unavailable: 503,
  ip_daily_limit: 429,
  site_daily_limit: 429,
  upstream_error: 502,
  internal_error: 500,
}

function json(statusCode: number, body: unknown): APIGatewayProxyResultV2 {
  // No CORS headers here: the Function URL adds them (adding them twice breaks browsers).
  return {
    statusCode,
    headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
    body: JSON.stringify(body),
  }
}

/** HMAC of the IP; the raw address is never stored or logged. */
export function hashIp(ip: string, key: string): string {
  return createHmac('sha256', `catchline-website-demo|${key}`).update(ip).digest('hex')
}

/** UTC day: counters reset at 00:00 UTC. */
export function utcDay(d: Date): string {
  return d.toISOString().slice(0, 10)
}

function header(event: APIGatewayProxyEventV2, name: string): string | undefined {
  for (const [k, v] of Object.entries(event.headers ?? {})) if (k.toLowerCase() === name) return v
  return undefined
}

function readToken(event: APIGatewayProxyEventV2): string | null {
  if (!event.body) return null
  try {
    const raw = event.isBase64Encoded ? Buffer.from(event.body, 'base64').toString('utf8') : event.body
    const body = JSON.parse(raw) as { token?: unknown }
    const token = body.token
    // Turnstile tokens are up to 2048 characters.
    return typeof token === 'string' && token.length > 0 && token.length <= 2048 ? token : null
  } catch {
    return null
  }
}

export function createDemoHandler(deps: DemoDeps) {
  const { config } = deps

  return async function handler(event: APIGatewayProxyEventV2): Promise<APIGatewayProxyResultV2> {
    const requestId = event.requestContext?.requestId
    let ipTag: string | undefined
    const reject = (error: DemoError, reason: string, extra: Record<string, unknown> = {}) => {
      deps.log({ msg: 'website demo', outcome: 'rejected', error, reason, requestId, ip: ipTag, ...extra })
      return json(STATUS[error], { error })
    }

    if (event.requestContext?.http?.method !== 'POST') return reject('method_not_allowed', 'method')
    if (header(event, 'origin') !== config.allowedOrigin) {
      return reject('origin_not_allowed', 'origin', { origin: header(event, 'origin')?.slice(0, 100) })
    }
    const token = readToken(event)
    if (!token) return reject('bad_request', 'no_token')
    const ip = event.requestContext.http.sourceIp

    // 2. Turnstile
    let verdict: TurnstileResult
    try {
      verdict = await deps.verifyTurnstile(token, ip)
    } catch (err) {
      return reject('verification_unavailable', 'siteverify_error', { detail: String(err).slice(0, 200) })
    }
    if (!verdict.success) {
      return reject('verification_failed', 'turnstile', { codes: verdict['error-codes'] })
    }
    if (verdict.hostname !== config.turnstileHostname) {
      return reject('verification_failed', 'hostname', { hostname: verdict.hostname })
    }
    if (verdict.action !== TURNSTILE_ACTION) {
      return reject('verification_failed', 'action', { action: verdict.action })
    }

    // 3. Daily counts. Keys live two days, then DynamoDB TTL removes them.
    const now = deps.now()
    const day = utcDay(now)
    const expires = Math.floor(now.getTime() / 1000) + 2 * 86400
    let ipKey: string
    try {
      const ipHash = hashIp(ip, await deps.ipHashKey())
      ipTag = ipHash.slice(0, 12)
      ipKey = `ip#${ipHash}#${day}`
    } catch (err) {
      return reject('internal_error', 'hash_key', { detail: String(err).slice(0, 200) })
    }
    const siteKey = `site#${day}`
    let ipCount: number | null
    let siteCount: number | null
    try {
      ipCount = await deps.counter.take(ipKey, config.perIpDaily, expires)
      if (ipCount === null) return reject('ip_daily_limit', 'ip_limit', { day })
      siteCount = await deps.counter.take(siteKey, config.siteDaily, expires)
      if (siteCount === null) {
        await deps.counter.release(ipKey).catch(() => {})
        return reject('site_daily_limit', 'site_limit', { day })
      }
    } catch (err) {
      return reject('internal_error', 'counter', { detail: String(err).slice(0, 200) })
    }

    // 4. The key
    try {
      const key = await deps.mintKey(`website-demo:${ipTag}`, config.maxSeconds, config.keyExpiresSeconds)
      deps.log({ msg: 'website demo', outcome: 'issued', requestId, ip: ipTag, day, ipCount, siteCount })
      return json(200, {
        apiKey: key.apiKey,
        expiresAt: key.expiresAt,
        websocketUrl: SONIOX_WEBSOCKET_URL,
        model: SONIOX_MODEL,
        maxSeconds: config.maxSeconds,
        remainingToday: Math.max(0, config.perIpDaily - ipCount),
      })
    } catch (err) {
      await Promise.all([deps.counter.release(ipKey), deps.counter.release(siteKey)]).catch(() => {})
      const status = (err as { status?: unknown }).status
      return reject('upstream_error', 'soniox', {
        upstreamStatus: typeof status === 'number' ? status : undefined,
        detail: err instanceof Error ? err.message.slice(0, 300) : String(err).slice(0, 300),
      })
    }
  }
}
