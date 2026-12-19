/** 抽出タイマーの残り時間（docs/frontend.md の「端末の機能」: 終わる時刻 − 今 で出す） */

/** 残りの秒数。切り上げて、0 より小さくしない */
export function remainingSeconds(endsAt: number, now: number): number {
  return Math.max(0, Math.ceil((endsAt - now) / 1000));
}

/** 秒数を「03:00」の形にする */
export function formatTimer(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  const mm = String(Math.floor(s / 60)).padStart(2, '0');
  const ss = String(s % 60).padStart(2, '0');
  return `${mm}:${ss}`;
}

/** 読み上げ用に「3分5秒」の形にする。「03:00」は「ゼロサン、ゼロゼロ」と読まれるため */
export function spokenTimer(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  const m = Math.floor(s / 60);
  const rest = s % 60;
  if (m === 0) return `${rest}秒`;
  return rest === 0 ? `${m}分` : `${m}分${rest}秒`;
}

/** 残りの割合（0〜1）。全体が 0 以下のときは 0 */
export function remainingRatio(remaining: number, total: number): number {
  if (total <= 0) return 0;
  return Math.min(1, Math.max(0, remaining / total));
}
