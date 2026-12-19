import type { Meta, StoryObj } from '@storybook/react-native';
import { View } from 'react-native';
import { fn } from 'storybook/test';

import { RegistrationMethodCard } from './registration-method-card';

const meta = {
  component: RegistrationMethodCard,
  args: {
    number: 1,
    title: 'バーコードから',
    description: '缶や箱の商品情報を読み取る',
    onPress: fn(),
  },
} satisfies Meta<typeof RegistrationMethodCard>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};

/** 新規茶葉追加画面と同じく3枚を並べる */
export const List: Story = {
  render: (args) => (
    <View>
      <View className="h-px bg-divider" />
      <RegistrationMethodCard {...args} />
      <RegistrationMethodCard
        {...args}
        number={2}
        title="写真から"
        description="包装やティーバッグを撮影する"
      />
      <RegistrationMethodCard
        {...args}
        number={3}
        title="手入力する"
        description="茶葉の情報を直接入力する"
      />
    </View>
  ),
};
