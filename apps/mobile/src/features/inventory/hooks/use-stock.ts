import { useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'expo-router';
import { useRef } from 'react';

import { $api } from '@/api/client';
import { toApiErrorKind } from '@/api/errors';
import { invalidateAfter } from '@/api/invalidation';

import { toTimerParams } from '../logic/brew-timer-params';

/** 自分の在庫一覧（GET /lots）。茶葉の詳細も、ここから自分の在庫を引く */
export function useLots() {
  return $api.useQuery('get', '/v1/lots');
}

/** 淹れる（POST /teas/{tea_id}/brews）。減らす在庫はサーバーが決める */
export function useBrew() {
  const queryClient = useQueryClient();
  return $api.useMutation('post', '/v1/teas/{tea_id}/brews', {
    // 一覧の取り直しを待たずに、すぐタイマーを開く
    onSuccess: () => {
      void invalidateAfter(queryClient, 'brewed');
    },
  });
}

/** 淹れた記録の取り消し（DELETE /brews/{brew_id}）。減らした残りを戻す */
export function useCancelBrew() {
  const queryClient = useQueryClient();
  return $api.useMutation('delete', '/v1/brews/{brew_id}', {
    // 淹れるときと違い、取り直し終わってからストックに戻す。戻った画面に、減ったままの残りを見せないため
    onSuccess: () => invalidateAfter(queryClient, 'brewed'),
    // 409 はもう取り消してある（応答を受け取れずにやり直したときなど）。残りが戻っているので、
    // 成功したときと同じく取り直し終わってから、画面の onError（ストックに戻る）を動かす
    onError: (error) =>
      toApiErrorKind(error) === 'conflict' ? invalidateAfter(queryClient, 'brewed') : undefined,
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
  // 送っている間の2回目の押下を無視する。isPending は描き直すまで変わらないので、すぐ立つ ref で止める。
  // 止めないと記録が2つつき、タイマーには後のほうしか渡らないので、先の記録を取り消せなくなる
  const sending = useRef(false);

  const start = ({ teaId, cups, steepSeconds }: StartBrew, onError?: (error: unknown) => void) => {
    if (sending.current) return;
    sending.current = true;
    brew.mutate(
      { params: { path: { tea_id: teaId } }, body: { cups } },
      {
        onSuccess: (response) =>
          router.push({ pathname: '/timer', params: toTimerParams(response, steepSeconds) }),
        onError,
        onSettled: () => {
          sending.current = false;
        },
      },
    );
  };

  return { start, isPending: brew.isPending };
}
