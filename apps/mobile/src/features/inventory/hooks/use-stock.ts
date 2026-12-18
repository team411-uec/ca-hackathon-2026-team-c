import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { invalidateAfter } from '@/api/invalidation';
import { brew, cancelBrew, listLots } from '@/mocks/fake-db';

export type { BrewResult, LotSummary } from '@/mocks/fake-db';

// TODO: 在庫・淹れるの API が openapi.json に入ったら、$api.useQuery / $api.useMutation に置き換える。
// それまでは偽のデータ（src/mocks/fake-db.ts）を使う。
// クエリのキーは openapi-react-query と同じ形にして、invalidateAfter がそのまま効くようにしておく

/** 自分の在庫一覧（GET /lots） */
export function useLots() {
  return useQuery({ queryKey: ['get', '/v1/lots'], queryFn: listLots });
}

/** 淹れる（POST /teas/{tea_id}/brews） */
export function useBrew() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ teaId, cups }: { teaId: string; cups: number }) => brew(teaId, cups),
    onSuccess: () => invalidateAfter(queryClient, 'brewed'),
  });
}

/** 淹れた記録の取り消し（DELETE /brews/{brew_id}） */
export function useCancelBrew() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (brewId: string) => cancelBrew(brewId),
    onSuccess: () => invalidateAfter(queryClient, 'brewed'),
  });
}
