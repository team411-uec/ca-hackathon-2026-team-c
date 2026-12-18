import type { Meta, StoryObj } from '@storybook/react-native';
import { fn } from 'storybook/test';

import { ScreenHeader } from './screen-header';

const meta = {
  component: ScreenHeader,
  args: {
    title: 'カメラで登録',
    description: 'バーコードや包装を撮影してください',
    onBack: fn(),
  },
} satisfies Meta<typeof ScreenHeader>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};

/** 説明なし（残量の入力） */
export const WithoutDescription: Story = {
  args: { title: '残量の入力', description: undefined },
};

/** 戻るなし（新規茶葉追加） */
export const WithoutBack: Story = {
  args: { title: '新規茶葉追加', description: '登録方法を選択する', onBack: undefined },
};
