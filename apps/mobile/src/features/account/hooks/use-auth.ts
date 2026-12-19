import type { Session } from '@/lib/supabase';
import { createContext, use } from 'react';

import type { Account, AuthStatus } from '../logic/auth-status';

export type AuthContextValue = {
  status: AuthStatus;
  session: Session | null;
  /** ゲストか、メールアドレスを登録済みか */
  account: Account;
  /** 匿名ログインか GET /me に失敗したときのエラー */
  error: unknown;
  retry: () => void;
};

export const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const value = use(AuthContext);
  if (!value) throw new Error('useAuth は AuthProvider の中で使う');
  return value;
}
