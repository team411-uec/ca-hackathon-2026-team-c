import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { View } from 'react-native';
import { fn } from 'storybook/test';

import type { LotSummary } from '../hooks/use-stock';
import { StockList } from './stock-list';

const lots: LotSummary[] = [
  {
    id: 'lot-1',
    teaId: 'tea-1',
    teaName: 'アールグレイ',
    form: 'leaf',
    remainingCount: 7,
    remainingGrams: 21,
    gramsPerCup: 3,
    openedOn: '2026-12-01',
    container: 'can',
    isStale: false,
    steepSeconds: 180,
  },
  {
    id: 'lot-2',
    teaId: 'tea-2',
    teaName: 'ダージリン',
    form: 'leaf',
    remainingCount: 3,
    remainingGrams: 9,
    gramsPerCup: 3,
    openedOn: '2026-09-01',
    container: 'clip_bag',
    isStale: true,
    steepSeconds: 150,
  },
  {
    id: 'lot-3',
    teaId: 'tea-3',
    teaName: 'アッサム',
    form: 'teabag',
    remainingCount: 12,
    remainingGrams: null,
    gramsPerCup: null,
    openedOn: null,
    container: 'box',
    isStale: false,
    steepSeconds: 120,
  },
];

const meta = {
  component: StockList,
  args: {
    lots,
    openLotId: null,
    onToggle: fn(),
    cups: 1,
    onChangeCups: fn(),
    onBrew: fn(),
    isBrewing: false,
    onPressDetail: fn(),
    onPressSearch: fn(),
    onPressAdd: fn(),
  },
  // 画面と同じ幅で見るため、Storybook の余白を打ち消す
  decorators: [
    (Story) => (
      <View className="-mx-4">
        <Story />
      </View>
    ),
  ],
} satisfies Meta<typeof StockList>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Closed: Story = {};

/** 1件目を開いたところ（Figma の「編集・追加画面」） */
export const Open: Story = { args: { openLotId: 'lot-1' } };

export const Empty: Story = { args: { lots: [] } };

/** 押して開け閉めできる */
export const Interactive: Story = {
  render: function Render(args) {
    const [openLotId, setOpenLotId] = useState<string | null>(null);
    const [cups, setCups] = useState(1);
    return (
      <StockList
        {...args}
        openLotId={openLotId}
        onToggle={(id) => {
          setOpenLotId((cur) => (cur === id ? null : id));
          setCups(1);
        }}
        cups={cups}
        onChangeCups={setCups}
      />
    );
  },
};
