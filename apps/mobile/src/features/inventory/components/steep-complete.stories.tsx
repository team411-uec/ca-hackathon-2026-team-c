import type { Meta, StoryObj } from '@storybook/react-native';
import { Text, View } from 'react-native';
import { fn } from 'storybook/test';

import { SectionHeading } from '@/components/ui/section-heading';
import { TextCard } from '@/components/ui/text-card';

import { SteepComplete } from './steep-complete';

const meta = {
  component: SteepComplete,
  args: { teaName: 'アールグレイ', total: 180, onBackToStock: fn() },
} satisfies Meta<typeof SteepComplete>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};

/** 蒸らし完了画面と同じく、Tips とお茶の情報一覧を続ける */
export const SteepCompleteLayout: Story = {
  render: (args) => (
    <View>
      <SectionHeading className="-ml-4 mb-4" title="蒸らし完了" size="medium" />
      <SteepComplete {...args} />
      <TextCard className="-mx-4 mt-6" title="Tips">
        <Text className="font-mincho text-body text-ink">
          緑茶・烏龍茶・紅茶は{'\n'}すべて同じ植物から作られる
        </Text>
      </TextCard>
      <TextCard className="-mx-4 mt-4" title="お茶の情報一覧" headingSize="medium">
        アールグレイ：産地　味わい　フレーバー
      </TextCard>
    </View>
  ),
};
