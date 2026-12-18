import { useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'expo-router';

import { $api } from '@/api/client';
import { invalidateAfter } from '@/api/invalidation';

import { toTimerParams } from '../logic/brew-timer-params';

/** 淹れる（POST /teas/{tea_id}/brews）。減らす在庫はサーバーが決める */
export function useBrew() {
  const queryClient = useQueryClient();
  return $api.useMutation('post', '/v1/teas/{tea_id}/brews', {
    onSuccess: () => invalidateAfter(queryClient, 'brewed'),
  });
}

/** 淹れた記録の取り消し（DELETE /brews/{brew_id}）。減らした残りを戻す */
export function useCancelBrew() {
  const queryClient = useQueryClient();
  return $api.useMutation('delete', '/v1/brews/{brew_id}', {
    onSuccess: () => invalidateAfter(queryClient, 'brewed'),
  });
}

type StartBrew = {
  teaId: string;
  cups: number;
  /** 一覧で蒸らし時間を変えたときの秒数。なければ応答の秒数を使う */
  steepSeconds?: number;
};

/**
 * 「紅茶を入れる」を押したときの処理。淹れた記録をつけてから、抽出タイマーを全画面で開く。
 * 先に記録をつけるのは、タイマーの「取り消し」で消す brew_id が要るから
 */
export function useStartBrew() {
  const router = useRouter();
  const brew = useBrew();

  const start = ({ teaId, cups, steepSeconds }: StartBrew, onError?: (error: unknown) => void) =>
    brew.mutate(
      { params: { path: { tea_id: teaId } }, body: { cups } },
      {
        onSuccess: (response) =>
          router.push({ pathname: '/timer', params: toTimerParams(response, steepSeconds) }),
        onError,
      },
    );

  return { start, isPending: brew.isPending };
}
