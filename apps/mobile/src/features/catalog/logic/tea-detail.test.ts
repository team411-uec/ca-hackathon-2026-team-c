import { toTeaDetail, type LotForDetail, type TeaForDetail } from './tea-detail';

const tea: TeaForDetail = {
  id: 'tea-1',
  name: 'アールグレイ',
  maker: 'トワイニング',
  origin_country: 'スリランカ',
  origin_region: 'ウバ',
  flavor_name: 'ベルガモット',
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

  it('香り・味・星評価は API にまだないので、空にする', () => {
    expect(toTeaDetail(tea, [])).toMatchObject({
      aroma: null,
      body: null,
      astringency: null,
      sweetness: null,
      rating: 0,
    });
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
});
