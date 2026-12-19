import { formatTimer, remainingRatio, remainingSeconds, spokenTimer } from './timer';

describe('remainingSeconds', () => {
  it('終わる時刻までの秒数を切り上げて返す', () => {
    expect(remainingSeconds(10_000, 0)).toBe(10);
    expect(remainingSeconds(10_000, 500)).toBe(10);
    expect(remainingSeconds(10_000, 9_001)).toBe(1);
  });

  it('終わる時刻を過ぎたら 0', () => {
    expect(remainingSeconds(10_000, 10_000)).toBe(0);
    expect(remainingSeconds(10_000, 20_000)).toBe(0);
  });
});

describe('formatTimer', () => {
  it('分と秒を2桁で出す', () => {
    expect(formatTimer(180)).toBe('03:00');
    expect(formatTimer(65)).toBe('01:05');
    expect(formatTimer(0)).toBe('00:00');
  });

  it('負の数は 00:00', () => {
    expect(formatTimer(-3)).toBe('00:00');
  });
});

describe('remainingRatio', () => {
  it('残り ÷ 全体 を 0〜1 で返す', () => {
    expect(remainingRatio(90, 180)).toBe(0.5);
    expect(remainingRatio(200, 180)).toBe(1);
    expect(remainingRatio(-1, 180)).toBe(0);
  });

  it('全体が 0 のときは 0', () => {
    expect(remainingRatio(0, 0)).toBe(0);
  });
});

describe('spokenTimer', () => {
  it('読み上げ用に「3分5秒」の形にする', () => {
    expect(spokenTimer(185)).toBe('3分5秒');
  });

  it('1分未満は秒だけにする', () => {
    expect(spokenTimer(42)).toBe('42秒');
  });

  it('ちょうどの分は分だけにする', () => {
    expect(spokenTimer(180)).toBe('3分');
  });

  it('0 以下は 0秒', () => {
    expect(spokenTimer(0)).toBe('0秒');
    expect(spokenTimer(-3)).toBe('0秒');
  });
});
