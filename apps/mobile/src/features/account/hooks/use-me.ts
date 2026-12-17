import { useQuery } from '@tanstack/react-query';

import type { Me } from '../logic/auth-status';

// TODO: GET /v1/me が openapi.json に入ったら、$api.useQuery('get', '/v1/me') に置き換える。
// それまでは好みが登録済みとして扱う
async function fetchMe(): Promise<Me> {
  return { hasPreferences: true };
}

export function useMe(userId: string | undefined) {
  return useQuery({ queryKey: ['me', userId], queryFn: fetchMe, enabled: userId !== undefined });
}
