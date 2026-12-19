import { formatDateValue, fromDateValue, toDateValue } from './date-value';

describe('toDateValue', () => {
  it('端末の暦の日付を YYYY-MM-DD にする（時刻は捨てる）', () => {
    expect(toDateValue(new Date(2026, 11, 1, 23, 59))).toBe('2026-12-01');
    expect(toDateValue(new Date(2026, 0, 9, 0, 0))).toBe('2026-01-09');
  });
});

describe('fromDateValue', () => {
  it('YYYY-MM-DD を、端末の時刻でその日の0時にする', () => {
    expect(fromDateValue('2026-12-01')).toEqual(new Date(2026, 11, 1));
  });

  it('暦にない日・形の違う文字列は null にする', () => {
    expect(fromDateValue('2026-02-29')).toBeNull();
    expect(fromDateValue('2026-13-01')).toBeNull();
    expect(fromDateValue('2026/12/01')).toBeNull();
    expect(fromDateValue('')).toBeNull();
  });

  it('うるう年の2月29日は受ける', () => {
    expect(fromDateValue('2028-02-29')).toEqual(new Date(2028, 1, 29));
  });

  it('toDateValue と行き来しても同じ日になる', () => {
    expect(toDateValue(fromDateValue('2026-03-31') as Date)).toBe('2026-03-31');
  });
});

describe('formatDateValue', () => {
  it('Figma の表示に合わせて YYYY/MM/DD にする', () => {
    expect(formatDateValue('2026-12-01')).toBe('2026/12/01');
  });

  it('読めない値は null にする', () => {
    expect(formatDateValue('abc')).toBeNull();
  });
});
