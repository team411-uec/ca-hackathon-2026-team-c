import { useQueryClient } from '@tanstack/react-query';

import { $api } from '@/api/client';
import { invalidateAfter } from '@/api/invalidation';

/** 在庫の編集（PATCH /v1/lots/{lot_id}）。直したら、ストックと茶葉の詳細を取り直す */
export function useUpdateLot() {
  const queryClient = useQueryClient();

  return $api.useMutation('patch', '/v1/lots/{lot_id}', {
    onSuccess: () => invalidateAfter(queryClient, 'lotChanged'),
  });
}
