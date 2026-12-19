/** ログイン状態（docs/frontend.md の「ログイン状態による振り分け」） */
export type AuthStatus = 'loading' | 'needsPreferences' | 'ready';

export type Me = { hasPreferences: boolean };

export function resolveAuthStatus({
  hasSession,
  me,
}: {
  hasSession: boolean;
  me: Me | undefined;
}): AuthStatus {
  if (!hasSession || me === undefined) return 'loading';
  return me.hasPreferences ? 'ready' : 'needsPreferences';
}

/**
 * ユーザーが入れ替わったか。入れ替わったら前のユーザーのデータ（TanStack Query のキャッシュ）を消す。
 * メールアドレスの登録やトークンの更新では ID が変わらないので、消さない
 */
export function hasUserChanged(prevUserId: string | undefined, nextUserId: string | undefined) {
  return prevUserId !== nextUserId;
}

/** 設定の画面で出し分けるアカウントの種類 */
export type Account = { kind: 'guest' } | { kind: 'registered'; email: string };

/** Supabase の User のうち、アカウントの種類を決めるのに使う項目 */
export type AccountUser = { is_anonymous?: boolean; email?: string };

/**
 * ゲスト（匿名ログイン）か、メールアドレスを登録済みかを決める。
 * 登録のコードを送っただけのあいだは、アドレスは new_email にだけ入り、is_anonymous も true のまま
 */
export function resolveAccount(user: AccountUser | undefined): Account {
  // アドレスがないのに登録済みにすると、ログアウトして戻れなくなるので、ゲストとして扱う
  if (!user || user.is_anonymous || !user.email) return { kind: 'guest' };
  return { kind: 'registered', email: user.email };
}

/**
 * メールアドレスでログインする前に「この端末の在庫は引き継がれません」と確かめるか。
 * 在庫の数が分からない（読み込み中・失敗）ときは、失ってから気づかないよう確かめる
 */
export function shouldWarnGuestStockLoss(account: Account, lotCount: number | undefined) {
  if (account.kind !== 'guest') return false;
  return lotCount === undefined || lotCount > 0;
}
