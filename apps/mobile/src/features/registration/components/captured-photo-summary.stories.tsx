import type { Meta, StoryObj } from '@storybook/react-native';

import { CapturedPhotoSummary } from './captured-photo-summary';

const meta = {
  component: CapturedPhotoSummary,
} satisfies Meta<typeof CapturedPhotoSummary>;

export default meta;

type Story = StoryObj<typeof meta>;

/** 写真の代わりに仮の表示を出す */
export const Placeholder: Story = {};

export const WithPhoto: Story = {
  args: { photo: require('@/assets/images/icon.png') },
};
