import type { Meta, StoryObj } from '@storybook/react-native';
import { Text, View } from 'react-native';
import { fn } from 'storybook/test';

import { InfoField } from '@/components/ui/info-field';
import { StarRating } from '@/components/ui/star-rating';
import { UnderlineButton } from '@/components/ui/underline-button';
import { StockInfo } from '@/features/inventory';

import { TasteProfile } from './taste-profile';

const meta = {
  component: TasteProfile,
  args: { aroma: '花・果実', body: 2, astringency: 1, sweetness: 2 },
} satisfies Meta<typeof TasteProfile>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};

/** 分からない項目があるとき */
export const Unknown: Story = { args: { aroma: null, astringency: null } };

/** 茶葉の情報画面と同じ並び */
export const TeaDetailLayout: Story = {
  render: (args) => (
    <View>
      <InfoField label="名称" value="アールグレイ" emphasized />
      <View className="mt-3 flex-row">
        <InfoField className="flex-1" label="産地" value="スリランカ" />
        <InfoField className="flex-1" label="フレーバー" value="ベルガモット" />
      </View>
      <View className="mt-2 h-px bg-divider" />
      <TasteProfile {...args} className="mt-2" />
      <View className="mt-4 h-px bg-divider" />
      <StockInfo
        className="mt-2"
        remainingCups={12}
        remainingGrams={36}
        gramsPerCup={3}
        openedOn="2026-12-01"
        container="can"
      />
      <View className="mt-2 flex-row items-center justify-between">
        <Text className="font-mincho text-subtitle text-ink">あなたの評価</Text>
        <StarRating value={2} max={3} label="あなたの評価" />
      </View>
      <View className="mt-3 flex-row justify-between">
        <UnderlineButton title="編集する" onPress={fn()} />
        <UnderlineButton title="戻る" onPress={fn()} />
      </View>
    </View>
  ),
};
