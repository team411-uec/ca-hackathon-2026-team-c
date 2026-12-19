import { supabase } from '@/lib/supabase';

import { toSendResult, toVerifyResult, type OtpFlow } from '../logic/email-otp';

/**
 * メールアドレスと確認コードの Supabase Auth の呼び出し（docs/architecture.md の「メールアドレスの登録とログイン」）。
 * 結果は logic/email-otp.ts で種類に直して返し、画面はその種類で分岐する
 */

/** 確認コードを送る。再送も同じ関数をもう一度呼ぶ（新しいコードが届き、古いコードは使えなくなる） */
export async function sendCode(flow: OtpFlow, email: string) {
  const address = email.trim();
  if (flow === 'register') {
    // 匿名ログインのまま、ゲストのアカウントにアドレスを付ける。ユーザー ID は変わらない。
    // 再送に resend({ type: 'email_change' }) を使うと、匿名のユーザーには成功が返るのに届かない
    const { error } = await supabase.auth.updateUser({ email: address });
    return toSendResult(flow, error);
  }
  // 未登録のアドレスでアカウントを作らない。未登録なら otp_disabled が返る
  const { error } = await supabase.auth.signInWithOtp({
    email: address,
    options: { shouldCreateUser: false },
  });
  return toSendResult(flow, error);
}

/**
 * 確認コードを確かめる。
 * - 登録: 同じユーザーのままセッションが更新される。refreshSession() でトークンを新しくする
 * - ログイン: 別のユーザーのセッションに入れ替わる。キャッシュを消して loading に戻すのは AuthProvider が行う
 */
export async function verifyCode(flow: OtpFlow, email: string, token: string) {
  const address = email.trim();
  const { error } = await supabase.auth.verifyOtp({
    email: address,
    token,
    type: flow === 'register' ? 'email_change' : 'email',
  });
  const result = toVerifyResult(error);
  if (result === 'verified' && flow === 'register') {
    // 失敗しても登録は済んでいる。トークンは期限が来れば自動で更新されるので、結果は待つだけにする
    await supabase.auth.refreshSession();
  }
  return result;
}

/**
 * ログアウトする。この端末のセッションだけを消す（ほかの端末のログインは残す）。
 * セッションがなくなると、AuthProvider が新しいゲストとして匿名ログインし直す
 */
export async function signOut() {
  const { error } = await supabase.auth.signOut({ scope: 'local' });
  return error === null;
}
