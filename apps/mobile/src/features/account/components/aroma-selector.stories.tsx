import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { fn } from 'storybook/test';

import { AromaSelector, type AromaKey } from './aroma-selector';

const meta = {
  component: AromaSelector,
  args: {
    value: ['floral', 'green'],
    onChange: fn(),
  },
} satisfies Meta<typeof AromaSelector>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const NoneSelected: Story = { args: { value: [] } };

/** 押すと選ぶ・外すを切り替えられる */
export const Interactive: Story = {
  render: () => {
    const [value, setValue] = useState<AromaKey[]>(['floral', 'green']);
    return <AromaSelector value={value} onChange={setValue} />;
  },
};
