// POST /api/tts-key (attested): a single-use Soniox text-to-speech key for one
// spoken sentence in face-to-face mode.
//
// Not metered on its own in v1: face-to-face counts against the allowance by
// listening time, like caption mode. Speech is only handed out while the user
// still has allowance left, so an exhausted account can't keep generating it.
import type { TemporaryKey } from './soniox.ts'

export interface TtsKeyDeps {
  /** Seconds of allowance left right now (the open lease counted as used). */
  remainingSeconds(): Promise<number>
  mintKey(): Promise<TemporaryKey>
}

export type TtsKeyResult =
  | { status: 200; body: { apiKey: string; expiresAt: string } }
  | { status: 402; body: { error: 'quota_exhausted' } }

export async function issueTtsKey(deps: TtsKeyDeps): Promise<TtsKeyResult> {
  if ((await deps.remainingSeconds()) <= 0) return { status: 402, body: { error: 'quota_exhausted' } }
  const key = await deps.mintKey()
  return { status: 200, body: { apiKey: key.apiKey, expiresAt: key.expiresAt } }
}
