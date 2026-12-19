// 日付だけの値（API の date 型と同じ YYYY-MM-DD の文字列）と、日付の部品が使う Date の行き来。
// 時刻とタイムゾーンでずれないよう、端末の暦の日付で扱う（toISOString は UTC になるので使わない）

const pad = (n: number) => String(n).padStart(2, '0');

/** 端末の暦で見た日付を YYYY-MM-DD にする。時刻は捨てる */
export function toDateValue(date: Date): string {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

/** YYYY-MM-DD を、端末の時刻でその日の0時の Date にする。形が違う・暦にない日は null */
export function fromDateValue(value: string): Date | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
  if (!match) return null;
  const [year, month, day] = [Number(match[1]), Number(match[2]), Number(match[3])];
  const date = new Date(year, month - 1, day);
  // 2026-02-29 は3月1日に繰り上がるので、組み立て直して同じ日か確かめる
  return date.getFullYear() === year && date.getMonth() === month - 1 && date.getDate() === day
    ? date
    : null;
}

/** 画面に出す形（Figma の「2026/12/01」）。読めない値は null */
export function formatDateValue(value: string): string | null {
  return fromDateValue(value) ? value.replaceAll('-', '/') : null;
}
