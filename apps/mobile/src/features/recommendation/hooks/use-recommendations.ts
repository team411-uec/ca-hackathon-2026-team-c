import { useQueryClient } from '@tanstack/react-query';
import { useMemo } from 'react';

import { $api } from '@/api/client';
import { toApiErrorKind } from '@/api/errors';

import { toToday } from '../logic/today';

// lat・lon は任意（ないときは気温なしで作る）。位置情報は、使うことが決まったときに足す
const todayInit = { params: { query: {} } } as const;

/** 今日のおすすめ（GET /v1/recommendations） */
export function useTodayRecommendation() {
  const query = $api.useQuery('get', '/v1/recommendations', todayInit, {
    // 通信できないときだけ、3回までやり直す
    retry: (count, error) => toApiErrorKind(error) === 'network' && count < 3,
  });
  const data = useMemo(() => (query.data ? toToday(query.data) : undefined), [query.data]);
  return { data, isLoading: query.isLoading, error: query.error, refetch: query.refetch };
}

/** 条件を選んで提案し直す（POST /v1/recommendations）。1日1回まで。2回目は 429 */
export function useRefreshRecommendation() {
  const queryClient = useQueryClient();
  return $api.useMutation('post', '/v1/recommendations', {
    // 応答は今日のおすすめと同じ形なので、取り直さず、そのまま今日のおすすめにする
    onSuccess: (response) =>
      queryClient.setQueryData(
        $api.queryOptions('get', '/v1/recommendations', todayInit).queryKey,
        response,
      ),
  });
}
