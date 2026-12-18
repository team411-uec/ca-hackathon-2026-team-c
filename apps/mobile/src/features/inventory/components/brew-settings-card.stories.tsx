import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { fn } from 'storybook/test';

import { BrewSettingsCard } from './brew-settings-card';

const meta = {
  component: BrewSettingsCard,
  args: {
    steepSeconds: 180,
    onPressSteepTime: fn(),
    cups: 1,
    maxCups: 7,
    onChangeCups: fn(),
    onBrew: fn(),
  },
} satisfies Meta<typeof BrewSettingsCard>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};

/** 淹れた記録を送っている間 */
export const Brewing: Story = { args: { isBrewing: true } };

/** 杯数を増減できる */
export const Interactive: Story = {
  render: function Render(args) {
    const [cups, setCups] = useState(1);
    return <BrewSettingsCard {...args} cups={cups} onChangeCups={setCups} />;
  },
};
