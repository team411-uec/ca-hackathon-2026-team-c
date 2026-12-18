import { $api } from '@/api/client';
import { toApiErrorKind } from '@/api/errors';
import { useLots } from '@/features/inventory';

import { toTeaDetail } from '../logic/tea-detail';

export type { TeaDetail } from '../logic/tea-detail';

/** 茶葉の詳細（GET /teas/{tea_id}）と、その茶葉の自分の在庫（GET /lots）を合わせる */
export function useTea(teaId: string) {
  const tea = $api.useQuery(
    'get',
    '/v1/teas/{tea_id}',
    { params: { path: { tea_id: teaId } } },
    {
      enabled: teaId !== '',
      // 404・422 はやり直しても変わらないので、すぐ「見つかりません」を出す。通信できないときだけ3回までやり直す
      retry: (count, error) => toApiErrorKind(error) === 'network' && count < 3,
    },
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
