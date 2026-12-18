import { useSyncExternalStore } from 'react';

import type { StockItem } from './components/stock-list';
import {
  adjustRemaining,
  remainingDisplay,
  showWarning,
  type LotEditValues,
} from './logic/lot-editor';

type PreviewLot = StockItem & { editValues: LotEditValues };

/** API が実装されるまでのデザイン確認専用のサンプル。在庫の永続保存は行わない。 */
const initial: PreviewLot[] = [
  {
    id: 'sample',
    teaId: 'sample',
    name: 'アールグレイ',
    remainingCups: 7,
    capacity: 10,
    unit: '杯',
    deteriorated: false,
    steepSeconds: 180,
    image: require('@/assets/images/inventory/earl-grey.jpg'),
    editValues: {
      amount: { kind: 'leaf', totalGrams: 30, remainingPercent: 70, gramsPerCup: 3 },
      openedDate: '2026-12-01',
      storage: 'can',
    },
  },
  {
    id: 'sample-2',
    teaId: 'sample-2',
    name: 'ダージリン',
    remainingCups: 3,
    capacity: 10,
    unit: '杯',
    deteriorated: true,
    steepSeconds: 180,
    image: require('@/assets/images/inventory/darjeeling.png'),
    editValues: {
      amount: { kind: 'leaf', totalGrams: 30, remainingPercent: 30, gramsPerCup: 3 },
      openedDate: '2026-10-01',
      storage: 'clip_bag',
    },
  },
];

export const previewItems = initial;

export function adjustedLot(lot: PreviewLot, delta: number): PreviewLot {
  const amount = adjustRemaining(lot.editValues.amount, delta);
  return {
    ...lot,
    remainingCups: remainingDisplay(amount),
    editValues: { ...lot.editValues, amount },
  };
}

export function adjustPreviewLot(id: string, delta: number) {
  items = items.map((lot) => (lot.id === id ? adjustedLot(lot, delta) : lot));
  listeners.forEach((listener) => listener());
}

export const previewBag: PreviewLot = {
  ...initial[0],
  id: 'sample-bag',
  teaId: 'sample-bag',
  name: 'アールグレイ（ティーバッグ）',
  capacity: 9999,
  unit: '個',
  remainingCups: 8,
  editValues: { amount: { kind: 'bag', count: 8 }, openedDate: '', storage: null },
};
let items: PreviewLot[] = process.env.EXPO_PUBLIC_API_MOCK === '1' ? [...initial, previewBag] : [];

const listeners = new Set<() => void>();
function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
function snapshot() {
  return items;
}
export function usePreviewLots() {
  return useSyncExternalStore(subscribe, snapshot, snapshot);
}

/** モックと画面遷移のストーリーで同じ保存処理を使う。劣化フラグはサンプルの値だけを参照する。 */
export function editedLot(lot: PreviewLot, values: LotEditValues): PreviewLot {
  const { amount, openedDate, storage } = values;
  const warning = initial.find((entry) => entry.id === lot.id)?.deteriorated ?? false;
  return {
    ...lot,
    editValues: values,
    remainingCups: remainingDisplay(amount),
    capacity: amount.kind === 'bag' ? 9999 : remainingDisplay({ ...amount, remainingPercent: 100 }),
    unit: amount.kind === 'bag' ? '個' : '杯',
    deteriorated: showWarning(warning, openedDate, storage),
  };
}

export function updatePreviewLot(lotId: string, values: LotEditValues) {
  items = items.map((lot) => (lot.id === lotId ? editedLot(lot, values) : lot));
  listeners.forEach((listener) => listener());
}
