import { remainingGrams, showWarning, remainingDisplay, validOpenedDate } from './lot-editor';

describe('remainingDisplay', () => {
  it('リーフは残量gと1杯分から杯数を出す', () => {
    expect(
      remainingDisplay({ kind: 'leaf', totalGrams: 30, remainingPercent: 70, gramsPerCup: 3 }),
    ).toBe(7);
    expect(
      remainingDisplay({ kind: 'leaf', totalGrams: 30, remainingPercent: 100, gramsPerCup: 2.5 }),
    ).toBe(12);
  });
  it('ティーバッグは個数をそのまま表示する', () => {
    expect(remainingDisplay({ kind: 'bag', count: 7 })).toBe(7);
  });
});

describe('validOpenedDate', () => {
  it('空欄と実在する日付を受け付ける', () => {
    expect(validOpenedDate('')).toBe(true);
    expect(validOpenedDate('2024-02-29')).toBe(true);
    expect(validOpenedDate('2026-02-29')).toBe(false);
    expect(validOpenedDate('2026-13-01')).toBe(false);
  });
});

describe('showWarning', () => {
  it('開封日・保存容器・サーバーの警告がすべてそろった場合だけ表示する', () => {
    expect(showWarning(true, '', 'can')).toBe(false);
    expect(showWarning(true, '2026-01-01', null)).toBe(false);
    expect(showWarning(false, '2026-01-01', 'can')).toBe(false);
    expect(showWarning(true, '2026-01-01', 'can')).toBe(true);
  });
});

describe('remainingGrams', () => {
  it('内容量と残りの割合から残量を求める', () => {
    expect(remainingGrams(60, 60)).toBe(36);
    expect(remainingGrams(25, 33)).toBe(8.25);
  });
  it('残量はゼロから内容量の範囲に収める', () => {
    expect(remainingGrams(30, -1)).toBe(0);
    expect(remainingGrams(30, 101)).toBe(30);
  });
});
