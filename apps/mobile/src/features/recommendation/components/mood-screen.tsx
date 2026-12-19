import { router } from 'expo-router';
import { useEffect } from 'react';
import { Alert } from 'react-native';
import { toApiErrorKind } from '@/api/errors';
import { MoodForm } from './mood-form';
import { useRefreshRecommendation, useTodayRecommendation } from '../hooks/use-recommendations';

function back() {
  if (router.canGoBack()) router.back();
  else router.replace('/home');
}

export function MoodScreen() {
  const today = useTodayRecommendation();
  const refresh = useRefreshRecommendation();
  // 提案し直せないなら、条件は選ばせずホームへ戻す。
  // 提案し直しが済んだあとも、今日のおすすめが更新されて canRefresh が false になるので、ここで戻る
  const cannotRefresh = today.data?.canRefresh === false;
  useEffect(() => {
    if (cannotRefresh && !refresh.isPending) back();
  }, [cannotRefresh, refresh.isPending]);

  return (
    <MoodForm
      busy={refresh.isPending}
      onBack={back}
      onSubmit={(conditions) =>
        refresh.mutate(
          { body: conditions },
          {
            onError: (error) => {
              if (toApiErrorKind(error) === 'quota_exceeded') {
                // 今日はもう提案し直している。取り直すと canRefresh が false になり、ホームへ戻る。
                // 取り直せなかったときは、何も起きないまま残らないよう、知らせてホームへ戻る
                void today.refetch().then((result) => {
                  if (!result.isError) return;
                  Alert.alert('今日はもう提案し直しています', 'ホームに戻ります');
                  back();
                });
                return;
              }
              Alert.alert(
                'おすすめを作れませんでした',
                '通信できるところで、もう一度試してください',
              );
            },
          },
        )
      }
    />
  );
}
