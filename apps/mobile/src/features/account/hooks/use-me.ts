import { $api } from '@/api/client';

import { toMe, type MeResponse } from '../logic/me';

/** GET /me を呼び、好みが登録済みかを返す。セッションができてから呼ぶ */
export function useMe(userId: string | undefined) {
  return $api.useQuery(
    'get',
    '/v1/me',
    {},
    // ユーザーが変わったときは auth-provider がキャッシュを消すので、キーにユーザーを入れなくてよい
    { enabled: userId !== undefined, select: (data: MeResponse) => toMe(data) },
  );
}
