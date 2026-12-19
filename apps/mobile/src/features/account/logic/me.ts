import type { Me } from './auth-status';

/**
 * GET /me の応答。好みが登録済みかは has_preferences で返る予定（docs/api.md）。
 * いまの暫定の応答には入っていないので、省略できる形で受ける
 */
export type MeResponse = { id: string; has_preferences?: boolean };

/** GET /me の応答から、振り分けに使う Me を作る */
export function toMe(response: MeResponse): Me {
  // 返らない間は、全員を好みの登録へ送らないよう、登録済みとして扱う
  return { hasPreferences: response.has_preferences ?? true };
}
