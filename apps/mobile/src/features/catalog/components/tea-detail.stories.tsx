import type { Meta, StoryObj } from '@storybook/react-native';
import { fn } from 'storybook/test';

import type { TeaDetail as TeaDetailData } from '../hooks/use-tea';
import type { TeaStock } from '../logic/tea-detail';
import { TeaDetail } from './tea-detail';

const leafStock: TeaStock = {
  form: 'leaf',
  remainingCount: 12,
  remainingGrams: 36,
  gramsPerCup: 3,
  openedOn: '2026-12-01',
  container: 'can',
};

// 型を付けて、詳細の型が変わったら例も直すよう型チェックで気づけるようにする
const tea: TeaDetailData = {
  id: 'tea-1',
  name: 'アールグレイ',
  maker: 'トワイニング',
  origin: 'スリランカ',
  flavor: 'ベルガモット',
  aroma: '花・果実',
  body: 2,
  astringency: 1,
  sweetness: 2,
  rating: 2,
  stock: leafStock,
};

const meta = {
  component: TeaDetail,
  args: { tea, onPressEdit: fn(), onPressRate: fn(), onPressBack: fn(), onPressAddStock: fn() },
} satisfies Meta<typeof TeaDetail>;

export default meta;

type Story = StoryObj<typeof meta>;

/** リーフの在庫があるとき（Figma の「茶葉の情報｜保存情報表示試作」） */
export const Leaf: Story = {};

export const Teabag: Story = {
  args: {
    tea: {
      ...tea,
      name: 'アッサム',
      stock: {
        ...leafStock,
        form: 'teabag',
        remainingCount: 12,
        remainingGrams: null,
        gramsPerCup: null,
      },
    },
  },
};

/** 1杯分の量が決まっていないリーフ。杯数を出さずにグラムだけ出す */
export const LeafUnknownCup: Story = {
  args: { tea: { ...tea, stock: { ...leafStock, remainingCount: null, gramsPerCup: null } } },
};

export const NoStock: Story = { args: { tea: { ...tea, stock: null, rating: 0 } } };
