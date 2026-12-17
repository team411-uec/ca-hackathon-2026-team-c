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
