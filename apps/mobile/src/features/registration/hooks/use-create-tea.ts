import { useQueryClient } from '@tanstack/react-query';

import { $api } from '@/api/client';
import { invalidateAfter } from '@/api/invalidation';

/** 手入力で新しい茶葉を作る（POST /v1/teas）。自分専用の茶葉になる */
export function useCreateTea() {
  const queryClient = useQueryClient();
  return $api.useMutation('post', '/v1/teas', {
    // 検索結果の取り直しを待たずに、次の画面へ進む
    onSuccess: () => {
      void invalidateAfter(queryClient, 'teaCreated');
    },
  });
}
