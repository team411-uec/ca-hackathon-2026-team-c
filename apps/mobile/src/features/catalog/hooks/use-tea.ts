import { useQuery } from '@tanstack/react-query';

import { getTea } from '@/mocks/fake-db';

export type { TeaDetail } from '@/mocks/fake-db';

// TODO: GET /v1/teas/{tea_id} が openapi.json に入ったら、$api.useQuery に置き換える。
// それまでは偽のデータ（src/mocks/fake-db.ts）を使う。
// クエリのキーは openapi-react-query と同じ形にして、invalidateAfter がそのまま効くようにしておく

/** 茶葉の詳細（GET /teas/{tea_id}） */
export function useTea(teaId: string) {
  return useQuery({
    queryKey: ['get', '/v1/teas/{tea_id}', { params: { path: { tea_id: teaId } } }],
    queryFn: () => getTea(teaId),
    enabled: teaId !== '',
  });
}
