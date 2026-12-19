import type { components } from '@/api/schema.gen';

import { CONTAINERS } from './components/container-picker';
import type { LotEditValues } from './logic/lot-editor';
import type { StockItem } from './types';

type Lot =
  components['schemas']['server__modules__inventory__adapters__inbound__http__LotResponse'];
type LotPatch = components['schemas']['LotPatchBody'];

export function toStockItem(lot: Lot): StockItem {
  const isBag = lot.remaining_count !== null;
  // リーフで1杯分の使用量が未設定だと remaining_cups は null。「分からない」を 0 杯にはしない
  const remaining = isBag ? lot.remaining_count : lot.remaining_cups;

  return {
    id: lot.id,
    teaId: lot.tea_id,
    name: lot.tea_name,
    remainingCups: remaining,
    capacity: lot.total_count ?? remaining ?? 0,
    unit: isBag ? '個' : '杯',
    deteriorated: Boolean(lot.deterioration_warning),
    // TODO: GET /v1/lots の応答に茶葉の蒸らし時間が入ったら、それを使う。
    // 今は初期値の180秒を出し、押したあとの記録（POST /teas/{tea_id}/brews）の応答の秒数をタイマーに使う
    steepSeconds: 180,
  };
}

export function toEditValues(lot: Lot): LotEditValues {
  const total = lot.total_g ?? 0;
  const remaining = lot.remaining_g ?? 0;

  return {
    amount:
      lot.remaining_count !== null
        ? { kind: 'bag', count: lot.remaining_count }
        : {
            kind: 'leaf',
            totalGrams: total,
            remainingPercent: total > 0 ? Math.min(100, Math.max(0, (remaining / total) * 100)) : 0,
            gramsPerCup: lot.grams_per_cup ?? 0,
          },
    openedDate: lot.opened_on ?? '',
    storage: CONTAINERS.find((c) => c.value === lot.container)?.value ?? null,
  };
}

/**
 * 編集の結果から、PATCH の本文を作る。送るのは、開いたときから変えた項目だけ。
 * 送らなかった項目は変わらない（docs/api.md）。変えていない項目まで送ると、
 * 内容量が未設定の在庫で残りの割合 0 を送って、残量を 0 にしてしまうため
 */
export function toLotPatch(values: LotEditValues, initial: LotEditValues): LotPatch {
  const { amount, storage, openedDate } = values;
  const before = initial.amount;
  const patch: LotPatch = {};

  // 保存容器と開封日は、null を送ると未設定に戻る
  if (storage !== initial.storage) patch.container = storage;
  if (openedDate !== initial.openedDate) patch.opened_on = openedDate || null;

  if (amount.kind === 'bag') {
    if (before.kind !== 'bag' || amount.count !== before.count) patch.count = amount.count;
  } else if (before.kind === 'leaf') {
    if (amount.remainingPercent !== before.remainingPercent) {
      patch.remaining_ratio = amount.remainingPercent / 100;
    }
    // 1杯分の使用量が未設定（0）のまま変えていなければ送らない。null や 0 は送れない
    if (amount.gramsPerCup !== before.gramsPerCup && amount.gramsPerCup > 0) {
      patch.grams_per_cup = amount.gramsPerCup;
    }
  }
  return patch;
}
