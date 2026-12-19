/** 確認コードの桁数（packages/supabase/config.jsonc の otp_length） */
export const OTP_LENGTH = 6;

/** 同じアドレスへ送り直せる間隔（config.jsonc の max_frequency） */
export const RESEND_INTERVAL_SECONDS = 60;

/**
 * 確認コードの欄に入った文字を、数字だけの6桁までにする。
 * 貼り付けた「123 456」「１２３４５６」も通すため、欄には maxLength を付けずにここで切る
 */
export function normalizeOtpInput(text: string) {
  return text
    .replace(/[０-９]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0xfee0))
    .replace(/\D/g, '')
    .slice(0, OTP_LENGTH);
}

/** 送る前の最小限の形のチェック。細かい判定は Supabase に任せる */
export function isEmailLike(value: string) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value.trim());
}

/** 登録（updateUser）とログイン（signInWithOtp）のどちらでコードを送ったか */
export type OtpFlow = 'register' | 'login';

/** Supabase の AuthError のうち、分岐に使う項目 */
export type OtpError = { code?: string; name?: string };

export type SendResult =
  | 'sent'
  | 'emailExists'
  | 'rateLimited'
  | 'invalidEmail'
  | 'network'
  | 'failed';

/** コードを送った結果を、画面で分岐する種類に直す（docs/architecture.md の「メールアドレスの登録とログイン」） */
export function toSendResult(flow: OtpFlow, error: OtpError | null): SendResult {
  if (!error) return 'sent';
  if (error.name === 'AuthRetryableFetchError') return 'network';
  switch (error.code) {
    // 未登録のアドレスでも、登録済みかどうかを漏らさないよう送れたときと同じに扱う
    case 'otp_disabled':
      return flow === 'login' ? 'sent' : 'failed';
    case 'email_exists':
      return 'emailExists';
    case 'over_email_send_rate_limit':
      return 'rateLimited';
    case 'email_address_invalid':
    case 'validation_failed':
      return 'invalidEmail';
    default:
      return 'failed';
  }
}

export type VerifyResult = 'verified' | 'invalidCode' | 'rateLimited' | 'network' | 'failed';

/** コードを確かめた結果を、画面で分岐する種類に直す */
export function toVerifyResult(error: OtpError | null): VerifyResult {
  if (!error) return 'verified';
  if (error.name === 'AuthRetryableFetchError') return 'network';
  switch (error.code) {
    // Supabase はコードの誤りも期限切れも otp_expired で返す
    case 'otp_expired':
      return 'invalidCode';
    case 'over_request_rate_limit':
      return 'rateLimited';
    default:
      return 'failed';
  }
}

/** 送り直せるまでの秒数。sentAt と now はミリ秒 */
export function resendWaitSeconds(sentAt: number | undefined, now: number) {
  if (sentAt === undefined) return 0;
  const left = RESEND_INTERVAL_SECONDS * 1000 - (now - sentAt);
  return left > 0 ? Math.ceil(left / 1000) : 0;
}
