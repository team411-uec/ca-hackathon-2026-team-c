import type { Meta, StoryObj } from '@storybook/react-native';

import { TextCard } from './text-card';

const meta = {
  component: TextCard,
  args: {
    title: 'Tips',
    children: '緑茶・烏龍茶・紅茶は\nすべて同じ植物から作られる',
    className: '-ml-4',
  },
} satisfies Meta<typeof TextCard>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Tips: Story = {};

export const TeaInfo: Story = {
  args: {
    title: 'お茶の情報一覧',
    headingSize: 'medium',
    children: 'アールグレイ：産地　味わい　フレーバー',
  },
};
