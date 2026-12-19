import { useEffect, useState } from 'react';

import { remainingSeconds } from '../logic/timer';

/**
 * 抽出タイマーの残り時間。「終わる時刻 − 今」で出すので、画面が止まっても時間はずれない
 * （docs/frontend.md の「端末の機能」）
 */
export function useCountdown(totalSeconds: number) {
  const [endsAt, setEndsAt] = useState(() => Date.now() + totalSeconds * 1000);
  // 止めている間は、止めたときの残り（ミリ秒）を持つ。秒に丸めると、再開のたびに最大1秒ずれるため
  const [pausedRemainingMs, setPausedRemainingMs] = useState<number | null>(null);
  const [now, setNow] = useState(() => Date.now());

  const paused = pausedRemainingMs !== null;
  const remaining = paused ? remainingSeconds(pausedRemainingMs, 0) : remainingSeconds(endsAt, now);
  const done = remaining <= 0;

  useEffect(() => {
    if (paused || done) return;
    const id = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(id);
  }, [paused, done]);

  const togglePause = () => {
    if (paused) {
      setEndsAt(Date.now() + pausedRemainingMs);
      setNow(Date.now());
      setPausedRemainingMs(null);
    } else {
      setPausedRemainingMs(Math.max(0, endsAt - Date.now()));
    }
  };

  return {
    remaining,
    /** 止めているときの残り（ミリ秒）。リングを止めた位置に描くのに使う */
    pausedRemainingMs,
    /** 動いている間だけ、終わる時刻。止めている・終わったときは null */
    endsAt: paused || done ? null : endsAt,
    paused,
    done,
    togglePause,
  };
}
