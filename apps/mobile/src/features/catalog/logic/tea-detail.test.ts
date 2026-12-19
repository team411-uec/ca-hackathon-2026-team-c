import { toTeaDetail, type LotForDetail, type TeaForDetail } from './tea-detail';

const tea: TeaForDetail = {
  id: 'tea-1',
  name: 'アールグレイ',
  maker: 'トワイニング',
  origin_country: 'スリランカ',
  origin_region: 'ウバ',
  flavor_name: 'ベルガモット',
  body: 2,
  astringency: 1,
  sweetness: 3,
};

const leafLot: LotForDetail = {
  tea_id: 'tea-1',
  form: 'leaf',
  remaining_g: 36,
  grams_per_cup: 3,
  remaining_cups: 12,
  remaining_count: null,
  opened_on: '2026-12-01',
  container: 'can',
  purchased_on: '2026-11-20',
  created_at: '2026-11-20T00:00:00+09:00',
  finished: false,
};

describe('toTeaDetail', () => {
  it('茶葉の項目を詳細の形にする。産地は国と地域をつなぐ', () => {
    const detail = toTeaDetail(tea, []);
    expect(detail).toMatchObject({
      id: 'tea-1',
      name: 'アールグレイ',
      maker: 'トワイニング',
      origin: 'スリランカ ウバ',
      flavor: 'ベルガモット',
    });
  });

  it('コク・渋み・甘みは茶葉の値を出す', () => {
    expect(toTeaDetail(tea, [])).toMatchObject({ body: 2, astringency: 1, sweetness: 3 });
  });

  it('コク・渋み・甘みが 1〜3 でなければ null にする', () => {
    expect(toTeaDetail({ ...tea, body: null, astringency: 0, sweetness: 4 }, [])).toMatchObject({
      body: null,
      astringency: null,
      sweetness: null,
    });
  });

  it('香りと星評価は API にまだないので、空にする', () => {
    expect(toTeaDetail(tea, [])).toMatchObject({ aroma: null, rating: 0 });
  });

  it('産地がどちらもなければ null', () => {
    expect(
      toTeaDetail({ ...tea, origin_country: null, origin_region: null }, []).origin,
    ).toBeNull();
  });

  it('リーフの在庫は、残り杯数とグラムを出す', () => {
    expect(toTeaDetail(tea, [leafLot]).stock).toEqual({
      form: 'leaf',
      remainingCount: 12,
      remainingGrams: 36,
      gramsPerCup: 3,
      openedOn: '2026-12-01',
      container: 'can',
    });
  });

  it('ティーバッグの在庫は、残り個数を出す', () => {
    const teabag: LotForDetail = {
      ...leafLot,
      form: 'teabag',
      remaining_g: null,
      grams_per_cup: null,
      remaining_cups: null,
      remaining_count: 8,
    };
    expect(toTeaDetail(tea, [teabag]).stock).toMatchObject({ form: 'teabag', remainingCount: 8 });
  });

  it('ほかの茶葉の在庫と、使い切った在庫は出さない', () => {
    const other = { ...leafLot, tea_id: 'tea-2' };
    const finished = { ...leafLot, finished: true };
    expect(toTeaDetail(tea, [other, finished]).stock).toBeNull();
  });

  it('同じ茶葉の在庫が複数あれば、残りを合計する（docs/spec.md）', () => {
    const second: LotForDetail = {
      ...leafLot,
      remaining_g: 50,
      remaining_cups: 16,
      opened_on: null,
      container: 'zip_bag',
    };
    expect(toTeaDetail(tea, [second, leafLot]).stock).toEqual({
      form: 'leaf',
      remainingCount: 28,
      remainingGrams: 86,
      gramsPerCup: 3,
      // 開封日と容器は、先に減らす開封済みの在庫のものを出す
      openedOn: '2026-12-01',
      container: 'can',
    });
  });

  it('ティーバッグが複数あれば、残り個数を合計する', () => {
    const teabag: LotForDetail = {
      ...leafLot,
      form: 'teabag',
      remaining_g: null,
      grams_per_cup: null,
      remaining_cups: null,
      remaining_count: 8,
    };
    expect(toTeaDetail(tea, [teabag, { ...teabag, remaining_count: 5 }]).stock).toMatchObject({
      remainingCount: 13,
    });
  });

  it('1杯分の量が分からないリーフは、残り杯数を null にしてグラムだけ出す', () => {
    const unknown: LotForDetail = { ...leafLot, grams_per_cup: null, remaining_cups: null };
    expect(toTeaDetail(tea, [unknown]).stock).toMatchObject({
      form: 'leaf',
      remainingCount: null,
      remainingGrams: 36,
      gramsPerCup: null,
    });
  });

  it('開封済みの在庫がなければ、購入日（なければ登録日）が古い未開封の在庫を次に減らす在庫にする', () => {
    const unopened = { ...leafLot, opened_on: null };
    const newer = { ...unopened, purchased_on: '2026-12-10', container: 'box' };
    const older = {
      ...unopened,
      purchased_on: null,
      created_at: '2026-11-01T00:00:00+09:00',
      container: 'zip_bag',
    };
    expect(toTeaDetail(tea, [newer, older]).stock).toMatchObject({
      openedOn: null,
      container: 'zip_bag',
    });
  });

  it('1杯分の量が分からない在庫が混ざっていても、グラムの合計と次に減らす在庫の1杯分の量から杯数を出す', () => {
    const unknown: LotForDetail = {
      ...leafLot,
      opened_on: null,
      remaining_g: 30,
      grams_per_cup: null,
      remaining_cups: null,
    };
    // 合計 36 + 30 = 66g、1杯 3g なので 22杯
    expect(toTeaDetail(tea, [leafLot, unknown]).stock).toMatchObject({
      remainingCount: 22,
      remainingGrams: 66,
      gramsPerCup: 3,
    });
  });
  it('残量 0 の在庫が混ざっていれば、残量がある在庫を次に減らす在庫にする（バックエンドの brew_planning.py とそろえる）', () => {
    const empty: LotForDetail = {
      ...leafLot,
      remaining_g: 0,
      remaining_cups: 0,
      grams_per_cup: 5,
      opened_on: '2026-11-01',
      container: 'zip_bag',
    };
    expect(toTeaDetail(tea, [empty, leafLot]).stock).toMatchObject({
      remainingCount: 12,
      remainingGrams: 36,
      gramsPerCup: 3,
      openedOn: '2026-12-01',
      container: 'can',
    });
  });

  it('ティーバッグでも、残り 0 個の在庫より残りがある在庫を次に減らす在庫にする', () => {
    const teabag: LotForDetail = {
      ...leafLot,
      form: 'teabag',
      remaining_g: null,
      grams_per_cup: null,
      remaining_cups: null,
      remaining_count: 8,
    };
    const empty = { ...teabag, remaining_count: 0, opened_on: '2026-11-01', container: 'box' };
    expect(toTeaDetail(tea, [empty, teabag]).stock).toMatchObject({
      remainingCount: 8,
      openedOn: '2026-12-01',
      container: 'can',
    });
  });

  it('どの在庫も残量 0 なら、いつもの順で次に減らす在庫を選ぶ', () => {
    const empty: LotForDetail = { ...leafLot, remaining_g: 0, remaining_cups: 0 };
    const older = { ...empty, opened_on: '2026-11-01', container: 'zip_bag' };
    expect(toTeaDetail(tea, [empty, older]).stock).toMatchObject({
      remainingGrams: 0,
      openedOn: '2026-11-01',
      container: 'zip_bag',
    });
  });

  it('グラムを合計するときの小数の誤差を丸める', () => {
    const a: LotForDetail = { ...leafLot, remaining_g: 0.1, remaining_cups: null };
    const b: LotForDetail = { ...a, remaining_g: 0.2, opened_on: null };
    // 0.1 + 0.2 は 0.30000000000000004 になるので、丸めて 0.3 にする
    expect(toTeaDetail(tea, [a, b]).stock).toMatchObject({ remainingGrams: 0.3 });
  });

  it('丸めたグラムの合計から杯数を出す（誤差で1杯少なくならない）', () => {
    const a: LotForDetail = {
      ...leafLot,
      remaining_g: 0.7,
      grams_per_cup: 0.1,
      remaining_cups: null,
    };
    const b: LotForDetail = { ...a, remaining_g: 0.2, opened_on: null };
    // 0.7 + 0.2 = 0.8999999999999999 のまま割ると 8 杯になる
    expect(toTeaDetail(tea, [a, b]).stock).toMatchObject({
      remainingGrams: 0.9,
      remainingCount: 9,
    });
  });
});
