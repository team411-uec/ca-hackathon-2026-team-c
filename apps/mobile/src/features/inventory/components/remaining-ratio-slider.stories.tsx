import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { fn } from 'storybook/test';

import { RemainingRatioSlider } from './remaining-ratio-slider';

const meta = {
  component: RemainingRatioSlider,
  args: {
    value: 60,
    onChange: fn(),
  },
} satisfies Meta<typeof RemainingRatioSlider>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const Empty: Story = { args: { value: 0 } };

export const Full: Story = { args: { value: 100 } };

/** つまみを動かすと数値が変わる */
export const Interactive: Story = {
  render: (args) => {
    const [value, setValue] = useState(60);
    return <RemainingRatioSlider {...args} value={value} onChange={setValue} />;
  },
};
