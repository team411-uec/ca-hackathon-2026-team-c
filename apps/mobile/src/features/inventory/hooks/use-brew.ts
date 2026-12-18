import { useQueryClient } from '@tanstack/react-query';
import { $api } from '@/api/client';
import { invalidateAfter } from '@/api/invalidation';

export function useBrewTea() {
  const queryClient = useQueryClient();

  return $api.useMutation('post', '/v1/teas/{tea_id}/brews', {
    onSuccess: () => invalidateAfter(queryClient, 'brewed'),
  });
}

export function useCancelBrew() {
  const queryClient = useQueryClient();

  return $api.useMutation('delete', '/v1/brews/{brew_id}', {
    onSuccess: () => invalidateAfter(queryClient, 'brewed'),
  });
}
