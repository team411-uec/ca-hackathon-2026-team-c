import { useQueryClient } from '@tanstack/react-query';

import { $api } from '@/api/client';
import { invalidateAfter } from '@/api/invalidation';

/** 在庫を足す（POST /v1/lots）。足したら、ストックと茶葉の詳細を取り直す */
export function useCreateLot() {
  const queryClient = useQueryClient();
  return $api.useMutation('post', '/v1/lots', {
    // 取り直し終わってからストックへ戻る。戻った画面に、足す前の一覧を見せないため
    onSuccess: () => invalidateAfter(queryClient, 'lotChanged'),
  });
}
