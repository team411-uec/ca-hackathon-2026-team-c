import { DEFAULT_STEEP_SECONDS, toTimerParams, type BrewForTimer } from './brew-timer-params';

// POST /v1/teas/{tea_id}/brews の応答のうち、タイマーが使う項目だけ
const response: BrewForTimer = {
  brew: { id: 'brew-1' },
  brew_time_sec: 210,
  tea: {
    id: 'tea-1',
    name: 'アールグレイ',
    flavor_name: 'ベルガモット',
    origin_country: '中国',
  },
  tip: { body: 'ポットを温めておくと香りが立ちます' },
};

describe('toTimerParams', () => {
  it('淹れた記録・茶葉・tips をタイマーに渡す値にする', () => {
    expect(toTimerParams(response)).toEqual({
      brewId: 'brew-1',
      teaId: 'tea-1',
      teaName: 'アールグレイ',
      steepSeconds: '210',
      teaSummary: 'アールグレイ　中国　ベルガモット',
      tip: 'ポットを温めておくと香りが立ちます',
    });
  });

  it('一覧で蒸らし時間を変えていたら、その秒数を使う', () => {
    expect(toTimerParams(response, 150).steepSeconds).toBe('150');
  });

  it('蒸らし時間がどこにもなければ、既定の秒数を使う', () => {
    expect(toTimerParams({ ...response, brew_time_sec: null }).steepSeconds).toBe(
      String(DEFAULT_STEEP_SECONDS),
    );
  });

  it('空の項目は茶葉の情報に入れない', () => {
    const tea = { ...response.tea, origin_country: null, flavor_name: null };
    expect(toTimerParams({ ...response, tea }).teaSummary).toBe('アールグレイ');
  });

  it('tips がなければ空にする', () => {
    expect(toTimerParams({ ...response, tip: null }).tip).toBe('');
  });
});
