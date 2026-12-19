import { remainingDisplay, showWarning, type LotEditValues } from './logic/lot-editor';
import type { StockItem } from './types';

/** Storybook 用の見本。本物の画面は API の応答（lot-mapper.ts）から作るので、アプリでは使わない */
type PreviewLot = StockItem & { editValues: LotEditValues };

export const previewItems: PreviewLot[] = [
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

export const previewBag: PreviewLot = {
  ...previewItems[0],
  id: 'sample-bag',
  teaId: 'sample-bag',
  name: 'アールグレイ（ティーバッグ）',
  capacity: 9999,
  unit: '個',
  remainingCups: 8,
  editValues: { amount: { kind: 'bag', count: 8 }, openedDate: '', storage: null },
};

/** 編集画面で保存したあとの見本。劣化の注意は、見本の元の値だけを見る */
export function editedLot(lot: PreviewLot, values: LotEditValues): PreviewLot {
  const { amount, openedDate, storage } = values;
  const warning = previewItems.find((entry) => entry.id === lot.id)?.deteriorated ?? false;
  return {
    ...lot,
    editValues: values,
    remainingCups: remainingDisplay(amount),
    capacity: amount.kind === 'bag' ? 9999 : remainingDisplay({ ...amount, remainingPercent: 100 }),
    unit: amount.kind === 'bag' ? '個' : '杯',
    deteriorated: showWarning(warning, openedDate, storage),
  };
}
