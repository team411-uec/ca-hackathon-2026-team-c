import type { components } from '@/api/schema.gen';

import { CONTAINERS } from './components/container-picker';
import type { LotEditValues } from './logic/lot-editor';
import type { StockItem } from './types';

type Lot =
  components['schemas']['server__modules__inventory__adapters__inbound__http__LotResponse'];
type LotPatch = components['schemas']['LotPatchBody'];

export function toStockItem(lot: Lot): StockItem {
  const isBag = lot.remaining_count !== null;
  const remaining = isBag ? (lot.remaining_count ?? 0) : (lot.remaining_cups ?? 0);

  return {
    id: lot.id,
    teaId: lot.tea_id,
    name: lot.tea_name,
    remainingCups: remaining,
    capacity: lot.total_count ?? remaining,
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

export function toLotPatch(values: LotEditValues): LotPatch {
  const { amount, storage, openedDate } = values;

  return {
    container: storage,
    opened_on: openedDate || null,
    ...(amount.kind === 'bag'
      ? { count: amount.count }
      : {
          remaining_ratio: amount.remainingPercent / 100,
          grams_per_cup: amount.gramsPerCup,
        }),
  };
}
