// Mints short-lived Soniox keys for browsers. Shared by the Lambda handler and
// the local Vite dev mock so both paths behave identically.
// API: https://soniox.com/docs/api-reference/auth/create_temporary_api_key

const SONIOX_TEMP_KEY_URL = 'https://api.soniox.com/v1/auth/temporary-api-key';

// The key only needs to live long enough for the browser to open the stream.
const EXPIRES_IN_SECONDS = 120;
// Each stream is capped; the client transparently reconnects with a fresh key.
const MAX_SESSION_DURATION_SECONDS = 2 * 60 * 60;

// Text-to-speech keys (face-to-face mode reads the user's words aloud). The app
// opens the connection when the user presses to talk, so the key only has to
// wait a few seconds; Soniox caps one generated clip at 2 minutes anyway.
// API: https://docs.soniox.com/api-reference/tts/websocket-api
export const TTS_KEY_EXPIRES_SECONDS = 60;
export const TTS_MAX_SESSION_SECONDS = 150;

export interface TemporaryKey {
  apiKey: string;
  expiresAt: string;
}

export class SonioxError extends Error {
  readonly status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function mintTemporaryKey(
  longLivedKey: string,
  clientReferenceId: string,
  /** Hard cap on the stream this key opens; Soniox disconnects at the limit. */
  maxSessionSeconds = MAX_SESSION_DURATION_SECONDS,
  /** How long the key may wait before it opens its stream. */
  expiresInSeconds = EXPIRES_IN_SECONDS,
): Promise<TemporaryKey> {
  return requestKey(longLivedKey, {
    usage_type: 'transcribe_websocket',
    expires_in_seconds: Math.max(1, Math.floor(expiresInSeconds)),
    single_use: true,
    max_session_duration_seconds: Math.max(1, Math.floor(maxSessionSeconds)),
    client_reference_id: clientReferenceId.slice(0, 256),
  });
}

/** A single-use key for one Soniox real-time TTS stream (`usage_type: tts_rt`). */
export async function mintTtsKey(longLivedKey: string, clientReferenceId: string): Promise<TemporaryKey> {
  return requestKey(longLivedKey, {
    usage_type: 'tts_rt',
    expires_in_seconds: TTS_KEY_EXPIRES_SECONDS,
    single_use: true,
    max_session_duration_seconds: TTS_MAX_SESSION_SECONDS,
    client_reference_id: clientReferenceId.slice(0, 256),
  });
}

async function requestKey(longLivedKey: string, body: Record<string, unknown>): Promise<TemporaryKey> {
  const res = await fetch(SONIOX_TEMP_KEY_URL, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${longLivedKey}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(8000),
  });

  if (!res.ok) {
    // Body may echo request details; keep only a short prefix and never the key.
    const detail = (await res.text()).slice(0, 300);
    throw new SonioxError(res.status, `Soniox temporary key request failed: ${res.status} ${detail}`);
  }

  const json = (await res.json()) as { api_key: string; expires_at: string };
  return { apiKey: json.api_key, expiresAt: json.expires_at };
}
