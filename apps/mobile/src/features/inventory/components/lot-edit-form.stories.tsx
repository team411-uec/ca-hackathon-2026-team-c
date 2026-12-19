import type { Meta, StoryObj } from '@storybook/react-native';
import { fn } from 'storybook/test';
import { StockStoryFrame } from './stock-story-frame';

import { LotEditForm } from './lot-edit-form';
import { previewBag } from '../preview-data';

const meta = {
  component: LotEditForm,
  args: {
    teaName: 'アールグレイ',
    initialValues: {
      amount: { kind: 'leaf', totalGrams: 60, remainingPercent: 60, gramsPerCup: 3 },
      openedDate: '',
      storage: null,
    },
    onSave: fn(),
    onCancel: fn(),
  },
  render: (args) => (
    <StockStoryFrame>
      <LotEditForm {...args} />
    </StockStoryFrame>
  ),
} satisfies Meta<typeof LotEditForm>;
export default meta;
type Story = StoryObj<typeof meta>;
export const Leaf: Story = {};
export const TeaBag: Story = {
  args: { initialValues: previewBag.editValues },
};

export const Storage: Story = { args: { initialContainersOpen: true } };
