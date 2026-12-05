// Lambda entry for the catchlineapp.com "Try it" Function URL (stack CatchlineWebsiteDemo).
// Real dependencies for websiteDemo.ts: Turnstile siteverify, SSM, DynamoDB, Soniox.
import { DynamoDBClient } from '@aws-sdk/client-dynamodb'
import { GetParameterCommand, SSMClient } from '@aws-sdk/client-ssm'
import { DynamoDBDocumentClient } from '@aws-sdk/lib-dynamodb'
import { createDemoHandler, type TurnstileResult } from './websiteDemo.ts'
import { dynamoCounter } from './websiteDemoCounter.ts'
import { mintTemporaryKey } from './soniox.ts'
import { getLongLivedKey } from './sonioxKey.ts'

const SITEVERIFY_URL = 'https://challenges.cloudflare.com/turnstile/v0/siteverify'
const env = (name: string): string => {
  const v = process.env[name]
  if (!v) throw new Error(`missing env ${name}`)
  return v
}

const ssm = new SSMClient({})
let turnstileSecret: Promise<string> | undefined
/** /catchline/turnstile-secret, read once per container; retried after a failure. */
function getTurnstileSecret(): Promise<string> {
  turnstileSecret ??= ssm
    .send(new GetParameterCommand({ Name: env('TURNSTILE_SECRET_PARAMETER'), WithDecryption: true }))
    .then((res) => {
      const value = res.Parameter?.Value
      if (!value) throw new Error('Turnstile secret parameter is empty')
      return value
    })
    .catch((err: unknown) => {
      turnstileSecret = undefined
      throw err
    })
  return turnstileSecret
}

async function verifyTurnstile(token: string, remoteIp: string): Promise<TurnstileResult> {
  const form = new URLSearchParams({ secret: await getTurnstileSecret(), response: token, remoteip: remoteIp })
  const res = await fetch(SITEVERIFY_URL, { method: 'POST', body: form, signal: AbortSignal.timeout(5000) })
  if (!res.ok) throw new Error(`siteverify ${res.status}`)
  return (await res.json()) as TurnstileResult
}

export const handler = createDemoHandler({
  config: {
    allowedOrigin: env('ALLOWED_ORIGIN'),
    turnstileHostname: env('TURNSTILE_HOSTNAME'),
    perIpDaily: Number(env('PER_IP_DAILY')),
    siteDaily: Number(env('SITE_DAILY')),
    maxSeconds: Number(env('MAX_SECONDS')),
    keyExpiresSeconds: Number(env('KEY_EXPIRES_SECONDS')),
  },
  verifyTurnstile,
  ipHashKey: getTurnstileSecret,
  mintKey: async (ref, maxSeconds, expiresIn) => mintTemporaryKey(await getLongLivedKey(), ref, maxSeconds, expiresIn),
  counter: dynamoCounter(DynamoDBDocumentClient.from(new DynamoDBClient({})), env('TABLE_NAME')),
  now: () => new Date(),
  // One JSON line per request for CloudWatch Logs Insights. Never keys, never raw IPs.
  log: (fields) => console.info(JSON.stringify({ level: 'info', ...fields })),
})
