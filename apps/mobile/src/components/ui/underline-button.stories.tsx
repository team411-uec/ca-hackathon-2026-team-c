import type { Meta, StoryObj } from '@storybook/react-native';
import { View } from 'react-native';
import { fn } from 'storybook/test';

import { UnderlineButton } from './underline-button';

const meta = {
  component: UnderlineButton,
  args: { title: '一時停止', onPress: fn() },
} satisfies Meta<typeof UnderlineButton>;

export default meta;

type Story = StoryObj<typeof meta>;

/** 一時停止・取り消し */
export const Small: Story = {};

/** 紅茶を入れる。画面の余白（p-4）を -mr-4 で打ち消して、右の壁まで線を伸ばす */
export const Large: Story = {
  args: { title: '紅茶を入れる', size: 'large', className: 'ml-32 -mr-4' },
};

/** 蒸らしタイマー画面のように、2つを区切り線をはさんで並べる */
export const Pair: Story = {
  render: (args) => (
    <View className="flex-row items-center justify-around">
      <UnderlineButton {...args} title="一時停止" />
      <View className="h-9 w-px bg-ink" />
      <UnderlineButton {...args} title="取り消し" />
    </View>
  ),
};

export const Loading: Story = { args: { title: '紅茶を入れる', size: 'large', isLoading: true } };

export const Disabled: Story = { args: { disabled: true } };
