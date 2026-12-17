import { QueryClient } from '@tanstack/react-query';
import createFetchClient, { type Middleware } from 'openapi-fetch';
import createClient from 'openapi-react-query';

import { supabase } from '@/lib/supabase';

import { ApiError } from './errors';
import type { paths } from './schema.gen';

// 401 のときにやり直せるよう、送る前の Request を取っておく
const pendingRequests = new Map<string, Request>();

const middleware: Middleware = {
  async onRequest({ id, request }) {
    const { data } = await supabase.auth.getSession();
    if (data.session) {
      request.headers.set('Authorization', `Bearer ${data.session.access_token}`);
    }
    pendingRequests.set(id, request.clone());
    return request;
  },

  async onResponse({ id, response }) {
    const original = pendingRequests.get(id);
    pendingRequests.delete(id);

    let result = response;
    // 401 なら、セッションを更新して1回だけやり直す。それでも 401 ならログアウトする
    if (result.status === 401 && original) {
      const { data } = await supabase.auth.refreshSession();
      if (data.session) {
        original.headers.set('Authorization', `Bearer ${data.session.access_token}`);
        result = await fetch(original);
      }
      if (result.status === 401) {
        await supabase.auth.signOut();
      }
    }

    // 画面が errors.ts で種類に直せるよう、2xx 以外はステータスを持ったエラーにして投げる
    if (!result.ok) {
      const body: unknown = await result
        .clone()
        .json()
        .catch(() => null);
      throw new ApiError(result.status, body);
    }
    return result;
  },

  onError({ id, error }) {
    pendingRequests.delete(id);
    return error instanceof Error ? error : new Error(String(error));
  },
};

export const fetchClient = createFetchClient<paths>({
  baseUrl: process.env.EXPO_PUBLIC_API_URL,
});
fetchClient.use(middleware);

/** API の呼び出しは、すべてこのクライアントを使う */
export const $api = createClient(fetchClient);

export const queryClient = new QueryClient();
