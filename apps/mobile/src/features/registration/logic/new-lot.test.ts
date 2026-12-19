import {
  initialLotInput,
  MAX_COUNT,
  remainingGramsPreview,
  toNewLotRequest,
  validateLotInput,
  type LotInput,
} from './new-lot';

const leaf: LotInput = {
  form: 'leaf',
  totalG: '60',
  gramsPerCup: '2.5',
  remainingPercent: 60,
  count: 1,
  container: null,
  openedOn: null,
};
const teabag: LotInput = { ...leaf, form: 'teabag', count: 8 };

describe('initialLotInput', () => {
  it('茶葉の内容量と推奨の1杯分の量があれば、初期値に入れる', () => {
    expect(
      initialLotInput({
        form: 'leaf',
        net_weight_g: 100,
        leaf_g_per_cup: 3,
        pieces_per_package: null,
      }),
    ).toMatchObject({ totalG: '100', gramsPerCup: '3', remainingPercent: 100 });
  });

  it('分からないものは空にする', () => {
    expect(
      initialLotInput({
        form: 'leaf',
        net_weight_g: null,
        leaf_g_per_cup: null,
        pieces_per_package: null,
      }),
    ).toMatchObject({ totalG: '', gramsPerCup: '' });
  });

  it('ティーバッグは入数を個数の初期値にし、なければ1個', () => {
    const base = { form: 'teabag', net_weight_g: null, leaf_g_per_cup: null } as const;
    expect(initialLotInput({ ...base, pieces_per_package: 10 }).count).toBe(10);
    expect(initialLotInput({ ...base, pieces_per_package: null }).count).toBe(1);
  });
});

describe('remainingGramsPreview', () => {
  it('内容量 × 残りの割合を返す', () => {
    expect(remainingGramsPreview('60', 60)).toBe(36);
  });

  it('内容量が数でないときは null', () => {
    expect(remainingGramsPreview('', 60)).toBeNull();
    expect(remainingGramsPreview('abc', 60)).toBeNull();
    expect(remainingGramsPreview('0', 60)).toBeNull();
  });
});

describe('validateLotInput', () => {
  it('リーフで内容量と1杯分が正の数なら、エラーなし', () => {
    expect(validateLotInput(leaf)).toEqual({});
  });

  it('リーフの内容量が空・0・数でないときはエラー', () => {
    for (const totalG of ['', '0', '-1', 'abc']) {
      expect(validateLotInput({ ...leaf, totalG }).totalG).toBeTruthy();
    }
  });

  it('桁が多すぎて無限大になる数は、内容量・1杯分とも受けない', () => {
    const huge = '9'.repeat(400);
    expect(validateLotInput({ ...leaf, totalG: huge }).totalG).toBeTruthy();
    expect(validateLotInput({ ...leaf, gramsPerCup: huge }).gramsPerCup).toBeTruthy();
    expect(remainingGramsPreview(huge, 60)).toBeNull();
  });

  it('リーフの1杯分が空・0・数でないときはエラー', () => {
    for (const gramsPerCup of ['', '0', 'x']) {
      expect(validateLotInput({ ...leaf, gramsPerCup }).gramsPerCup).toBeTruthy();
    }
  });

  it('ティーバッグは1個以上ならエラーなし、0個はエラー', () => {
    expect(validateLotInput(teabag)).toEqual({});
    expect(validateLotInput({ ...teabag, count: 0 }).count).toBeTruthy();
  });

  it('ティーバッグの個数が上限（MAX_COUNT）を超えたらエラー、上限ちょうどはエラーなし', () => {
    expect(validateLotInput({ ...teabag, count: MAX_COUNT })).toEqual({});
    expect(validateLotInput({ ...teabag, count: MAX_COUNT + 1 }).count).toBeTruthy();
  });

  it('ティーバッグでは、g の欄が空でもエラーにしない', () => {
    expect(validateLotInput({ ...teabag, totalG: '', gramsPerCup: '' })).toEqual({});
  });
});

describe('toNewLotRequest', () => {
  it('リーフは g の3項目だけを送る（割合は 0〜1）', () => {
    expect(toNewLotRequest('tea-1', leaf)).toEqual({
      tea_id: 'tea-1',
      total_g: 60,
      remaining_ratio: 0.6,
      grams_per_cup: 2.5,
    });
  });

  it('ティーバッグは個数だけを送る', () => {
    expect(toNewLotRequest('tea-1', teabag)).toEqual({ tea_id: 'tea-1', count: 8 });
  });

  it('選んだ保存容器と開封日は、入れたときだけ送る', () => {
    expect(
      toNewLotRequest('tea-1', { ...teabag, container: 'box', openedOn: '2026-12-01' }),
    ).toEqual({ tea_id: 'tea-1', count: 8, container: 'box', opened_on: '2026-12-01' });
  });

  it('リーフでも、入れた開封日を送る', () => {
    expect(toNewLotRequest('tea-1', { ...leaf, openedOn: '2026-11-30' })).toEqual({
      tea_id: 'tea-1',
      total_g: 60,
      remaining_ratio: 0.6,
      grams_per_cup: 2.5,
      opened_on: '2026-11-30',
    });
  });

  it('開封日を未設定に戻したら（null）、opened_on を送らない', () => {
    expect(toNewLotRequest('tea-1', { ...teabag, openedOn: null })).not.toHaveProperty('opened_on');
  });

  it('割合の丸め誤差を出さない（35% → 0.35）', () => {
    expect(toNewLotRequest('tea-1', { ...leaf, remainingPercent: 35 })).toMatchObject({
      remaining_ratio: 0.35,
    });
  });

  it('入力に誤りがあるときは投げる', () => {
    expect(() => toNewLotRequest('tea-1', { ...leaf, totalG: '' })).toThrow();
  });
});
