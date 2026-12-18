import { useQueryClient } from '@tanstack/react-query';
import { $api } from '@/api/client';
import { invalidateAfter } from '@/api/invalidation';

export function useLots() {
  return $api.useQuery('get', '/v1/lots');
}

export function useUpdateLot() {
  const queryClient = useQueryClient();

  return $api.useMutation('patch', '/v1/lots/{lot_id}', {
    onSuccess: () => invalidateAfter(queryClient, 'lotChanged'),
  });
}
