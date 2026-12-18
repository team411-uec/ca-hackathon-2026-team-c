import type { Container } from '../components/container-picker';

/** API 接続前の画面入力用の型。サーバーのデータ型とは独立させる。 */
export type LotAmount =
  | { kind: 'leaf'; totalGrams: number; remainingPercent: number; gramsPerCup: number }
  | { kind: 'bag'; count: number };

export type LotEditValues = { amount: LotAmount; openedDate: string; storage: Container | null };

/** リーフの残りの量。表示の丸めは呼び出し側で行う。 */
export function remainingGrams(totalGrams: number, remainingPercent: number) {
  return (Math.max(0, totalGrams) * Math.min(100, Math.max(0, remainingPercent))) / 100;
}

/** 表示確認用の残量計算。本番では API から受け取った計算結果を表示する。 */
export function remainingDisplay(amount: LotAmount): number {
  if (amount.kind === 'bag') return Math.max(0, Math.floor(amount.count));
  if (amount.gramsPerCup <= 0) return 0;
  return Math.floor(
    remainingGrams(amount.totalGrams, amount.remainingPercent) / amount.gramsPerCup + 1e-9,
  );
}

export function validOpenedDate(value: string): boolean {
  if (value === '') return true;
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const date = new Date(`${value}T00:00:00Z`);
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
}

/** 劣化のしきい値はサーバー側で判定する。 */
export function showWarning(flag: boolean, openedDate: string, storage: Container | null) {
  return flag && Boolean(openedDate && storage);
}

/** 一覧での杯数・個数の補正。リーフの1杯未満の端数は保持する。 */
export function adjustRemaining(amount: LotAmount, delta: number): LotAmount {
  if (amount.kind === 'bag')
    return { ...amount, count: Math.min(9999, Math.max(0, amount.count + delta)) };
  if (amount.totalGrams <= 0 || amount.gramsPerCup <= 0) return amount;
  const percent = amount.remainingPercent + (delta * 100 * amount.gramsPerCup) / amount.totalGrams;
  return { ...amount, remainingPercent: Math.min(100, Math.max(0, percent)) };
}
