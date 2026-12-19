/** 画面が分岐に使うエラーの種類（docs/frontend.md の「エラーと AI が使えないときの分岐」） */
export type ApiErrorKind =
  | 'quota_exceeded'
  | 'ai_unavailable'
  | 'not_shareable'
  | 'invalid'
  | 'not_found'
  | 'conflict'
  | 'network'
  | 'unknown';

/** API が 2xx 以外を返したときに、client.ts が投げるエラー */
export class ApiError extends Error {
  readonly status: number;
  readonly body: unknown;

  constructor(status: number, body: unknown) {
    super(`API error: ${status}`);
    this.name = 'ApiError';
    this.status = status;
    this.body = body;
  }
}

export function toApiErrorKind(error: unknown): ApiErrorKind {
  if (error instanceof ApiError) {
    switch (error.status) {
      case 429:
        return 'quota_exceeded';
      case 503:
        return 'ai_unavailable';
      case 422:
        // FastAPI の入力の検証は detail を配列で返す。not_shareable の応答の形は api.md で未定
        return isValidationBody(error.body) ? 'invalid' : 'not_shareable';
      case 404:
        return 'not_found';
      case 409:
        return 'conflict';
      default:
        return 'unknown';
    }
  }
  // React Native の fetch は、通信できないときに TypeError を投げる
  if (error instanceof TypeError) return 'network';
  return 'unknown';
}

function isValidationBody(body: unknown): boolean {
  return (
    typeof body === 'object' &&
    body !== null &&
    Array.isArray((body as { detail?: unknown }).detail)
  );
}
