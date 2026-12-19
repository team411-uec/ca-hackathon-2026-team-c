import type { components } from '@/api/schema.gen';

import { toLotPatch, toStockItem } from './lot-mapper';
import type { LotEditValues } from './logic/lot-editor';

const leaf: LotEditValues = {
  amount: { kind: 'leaf', totalGrams: 30, remainingPercent: 70, gramsPerCup: 3 },
  openedDate: '2026-12-01',
  storage: 'can',
};
const bag: LotEditValues = {
  amount: { kind: 'bag', count: 8 },
  openedDate: '',
  storage: null,
};

describe('toLotPatch', () => {
  it('何も変えていなければ、何も送らない', () => {
    expect(toLotPatch(leaf, leaf)).toEqual({});
    expect(toLotPatch(bag, bag)).toEqual({});
  });

  it('変えた項目だけ送る（残りの割合は 0〜1 にする）', () => {
    const edited = { ...leaf, amount: { ...leaf.amount, remainingPercent: 40 } } as LotEditValues;
    expect(toLotPatch(edited, leaf)).toEqual({ remaining_ratio: 0.4 });
  });

  it('保存容器と開封日は、消したときに null を送って未設定に戻す', () => {
    expect(toLotPatch({ ...leaf, storage: null, openedDate: '' }, leaf)).toEqual({
      container: null,
      opened_on: null,
    });
  });

  it('個数を変えたときは count を送る', () => {
    expect(toLotPatch({ ...bag, amount: { kind: 'bag', count: 5 } }, bag)).toEqual({ count: 5 });
  });

  it('内容量・1杯分が未設定の在庫で、容器だけ直したときは、残量に触れない', () => {
    // 内容量・1杯分が未設定（null）の在庫は、どちらも 0 として開く
    const unset: LotEditValues = {
      amount: { kind: 'leaf', totalGrams: 0, remainingPercent: 0, gramsPerCup: 0 },
      openedDate: '',
      storage: null,
    };
    expect(toLotPatch({ ...unset, storage: 'can' }, unset)).toEqual({ container: 'can' });
  });

  it('1杯分が未設定のままなら、0 を送らない', () => {
    const unset: LotEditValues = {
      amount: { kind: 'leaf', totalGrams: 30, remainingPercent: 50, gramsPerCup: 0 },
      openedDate: '',
      storage: null,
    };
    expect(toLotPatch(unset, unset)).toEqual({});
  });
});

type Lot =
  components['schemas']['server__modules__inventory__adapters__inbound__http__LotResponse'];

const baseLot: Lot = {
  id: 'lot-1',
  tea_id: 'tea-1',
  tea_name: 'アールグレイ',
  form: 'leaf',
  total_g: 100,
  remaining_g: 36,
  grams_per_cup: 3,
  remaining_cups: 12,
  total_count: null,
  remaining_count: null,
  container: null,
  purchased_on: null,
  opened_on: null,
  finished: false,
  created_at: '2026-12-01T00:00:00+09:00',
  expected_empty_on: null,
  deterioration_warning: null,
};

describe('toStockItem', () => {
  it('リーフは残り杯数、ティーバッグは残りの個数を出す', () => {
    expect(toStockItem(baseLot)).toMatchObject({ remainingCups: 12, unit: '杯' });
    expect(
      toStockItem({ ...baseLot, form: 'tea_bag', remaining_cups: null, remaining_count: 8 }),
    ).toMatchObject({ remainingCups: 8, unit: '個' });
  });

  it('1杯分の使用量が未設定で杯数が分からないときは、0 ではなく null にする', () => {
    expect(toStockItem({ ...baseLot, grams_per_cup: null, remaining_cups: null })).toMatchObject({
      remainingCups: null,
      unit: '杯',
    });
  });
});
