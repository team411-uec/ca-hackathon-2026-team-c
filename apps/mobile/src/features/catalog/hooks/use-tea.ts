import { $api } from '@/api/client';
import { useLots } from '@/features/inventory';

import { toTeaDetail } from '../logic/tea-detail';

export type { TeaDetail } from '../logic/tea-detail';

/** 茶葉の詳細（GET /teas/{tea_id}）と、その茶葉の自分の在庫（GET /lots）を合わせる */
export function useTea(teaId: string) {
  const tea = $api.useQuery(
    'get',
    '/v1/teas/{tea_id}',
    { params: { path: { tea_id: teaId } } },
    { enabled: teaId !== '' },
  );
  const lots = useLots();

  return {
    data: tea.data && lots.data ? toTeaDetail(tea.data, lots.data) : undefined,
    isLoading: tea.isLoading || lots.isLoading,
    error: tea.error ?? lots.error,
    refetch: () => {
      void tea.refetch();
      void lots.refetch();
    },
  };
}
