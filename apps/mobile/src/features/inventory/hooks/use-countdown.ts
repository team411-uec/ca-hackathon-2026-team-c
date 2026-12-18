import { useEffect, useState } from 'react';

import { remainingSeconds } from '../logic/timer';

/**
 * 抽出タイマーの残り時間。「終わる時刻 − 今」で出すので、画面が止まっても時間はずれない
 * （docs/frontend.md の「端末の機能」）
 */
export function useCountdown(totalSeconds: number) {
  const [endsAt, setEndsAt] = useState(() => Date.now() + totalSeconds * 1000);
  // 止めている間は、止めたときの残りを持つ
  const [pausedRemaining, setPausedRemaining] = useState<number | null>(null);
  const [now, setNow] = useState(() => Date.now());

  const paused = pausedRemaining !== null;
  const remaining = paused ? pausedRemaining : remainingSeconds(endsAt, now);
  const done = remaining <= 0;

  useEffect(() => {
    if (paused || done) return;
    const id = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(id);
  }, [paused, done]);

  const togglePause = () => {
    if (paused) {
      setEndsAt(Date.now() + pausedRemaining * 1000);
      setNow(Date.now());
      setPausedRemaining(null);
    } else {
      setPausedRemaining(remainingSeconds(endsAt, Date.now()));
    }
  };

  return { remaining, paused, done, togglePause };
}
