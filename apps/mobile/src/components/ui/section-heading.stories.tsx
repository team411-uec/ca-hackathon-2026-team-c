import type { Meta, StoryObj } from '@storybook/react-native';

import { SectionHeading } from './section-heading';

const meta = {
  component: SectionHeading,
  // Storybook の余白（p-4）を打ち消して、下線を左の壁から引く
  args: { title: '本日のおすすめ', className: '-ml-4' },
} satisfies Meta<typeof SectionHeading>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Large: Story = {};

export const Medium: Story = { args: { title: '蒸らし中', size: 'medium' } };
