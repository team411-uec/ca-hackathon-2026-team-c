import { useQuery } from '@tanstack/react-query';

import { fetchClient } from '@/api/client';
import type { Me } from '../logic/auth-status';

async function fetchMe(): Promise<Me> {
  if (process.env.EXPO_PUBLIC_API_MOCK !== '1') {
    await fetchClient.GET('/v1/me');
  }

  return { hasPreferences: true };
}

export function useMe(userId: string | undefined) {
  return useQuery({
    queryKey: ['get', '/v1/me', userId],
    queryFn: fetchMe,
    enabled: userId !== undefined,
  });
}
