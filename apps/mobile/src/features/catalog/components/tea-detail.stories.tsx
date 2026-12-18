import type { Meta, StoryObj } from '@storybook/react-native';
import { fn } from 'storybook/test';

import { TeaDetail } from './tea-detail';

const tea = {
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
  stock: {
    id: 'lot-1',
    teaId: 'tea-1',
    teaName: 'アールグレイ',
    form: 'leaf',
    remainingCount: 12,
    remainingGrams: 36,
    gramsPerCup: 3,
    openedOn: '2026-12-01',
    container: 'can',
    isStale: false,
    steepSeconds: 180,
  },
} as const;

const meta = {
  component: TeaDetail,
  args: { tea, onPressEdit: fn(), onPressBack: fn(), onPressAddStock: fn() },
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
        ...tea.stock,
        form: 'teabag',
        remainingCount: 12,
        remainingGrams: null,
        gramsPerCup: null,
      },
    },
  },
};

export const NoStock: Story = { args: { tea: { ...tea, stock: null, rating: 0 } } };
