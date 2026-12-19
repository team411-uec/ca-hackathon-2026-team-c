import { useRef, useState } from 'react';

import { $api } from '@/api/client';

/**
 * タイマー中に Tips を入れ替える（GET /v1/tips/random）。
 * 最初は淹れたときの応答に付いてきた Tips を出し、押されたら1件取り直す。
 * 取った Tips はキャッシュに残さないので、前のタイマーの Tips が次のタイマーで出ることはない
 */
export function useTip(initial: string) {
  const [tip, setTip] = useState(initial);
  const [isPending, setIsPending] = useState(false);
  const sending = useRef(false);
  const fetchTip = $api.useMutation('get', '/v1/tips/random');

  const swap = async (onError: (error: unknown) => void) => {
    // 送っている間に、もう一度送らない
    if (sending.current) return;
    sending.current = true;
    setIsPending(true);
    try {
      let next = await fetchTip.mutateAsync({});
      // 本物の API はランダムに返すので、いまと同じなら1回だけ取り直す（押しても変わらないように見えないように）
      if (next.body === tip) next = await fetchTip.mutateAsync({});
      setTip(next.body);
    } catch (error) {
      onError(error);
    } finally {
      sending.current = false;
      setIsPending(false);
    }
  };

  return { tip, swap, isPending };
}
