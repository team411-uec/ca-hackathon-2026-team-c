import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState, type ReactNode } from 'react';

import { supabase, type Session } from '@/lib/supabase';

import { AuthContext } from '../hooks/use-auth';
import { useMe } from '../hooks/use-me';
import { hasUserChanged, resolveAccount, resolveAuthStatus } from '../logic/auth-status';

/** セッションを持ち、なければ自動で匿名ログインする。ログイン状態を Context で配る */
export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [session, setSession] = useState<Session | null>(null);
  const [initialized, setInitialized] = useState(false);
  const [signInError, setSignInError] = useState<unknown>(null);
  const [attempt, setAttempt] = useState(0);
  const userId = session?.user.id;
  const me = useMe(userId);
  const lastUserId = useRef<string | undefined>(undefined);

  useEffect(() => {
    // 最初の通知（INITIAL_SESSION）で、保存済みのセッションの有無が分かる
    const { data } = supabase.auth.onAuthStateChange((_event, next) => {
      // ユーザーが変わったら（ログアウト・別のアカウントでログイン）、前のユーザーのデータを消す。
      // 新しいユーザーの GET /me を始める前に消すため、セッションを入れ替える前に行う
      if (hasUserChanged(lastUserId.current, next?.user.id)) {
        lastUserId.current = next?.user.id;
        queryClient.clear();
      }
      setSession(next);
      setInitialized(true);
    });
    return () => data.subscription.unsubscribe();
  }, [queryClient]);

  useEffect(() => {
    // onAuthStateChange の中で supabase を呼ぶと止まることがあるので、ここで匿名ログインする
    if (!initialized || session) return;
    supabase.auth.signInAnonymously().then(({ error }) => {
      if (error) setSignInError(error);
    });
  }, [initialized, session, attempt]);

  const retry = () => {
    setSignInError(null);
    setAttempt((n) => n + 1);
    if (userId) void me.refetch();
  };

  const value = {
    status: resolveAuthStatus({ hasSession: session !== null, me: me.data }),
    session,
    account: resolveAccount(session?.user),
    error: signInError ?? me.error,
    retry,
  };
  return <AuthContext value={value}>{children}</AuthContext>;
}
