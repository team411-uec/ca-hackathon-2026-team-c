import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { View } from 'react-native';

import type { TeaFormKind } from '../logic/new-tea';
import { TeaFormKindRow } from './tea-form-kind-row';

const meta = {
  component: TeaFormKindRow,
  args: { value: null, onChange: () => {} },
  decorators: [
    (Story) => (
      <View className="bg-cream p-6">
        <Story />
      </View>
    ),
  ],
} satisfies Meta<typeof TeaFormKindRow>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Unselected: Story = {};

export const Leaf: Story = { args: { value: 'leaf' } };

export const Interactive: Story = {
  render: () => {
    const [value, setValue] = useState<TeaFormKind | null>(null);
    return <TeaFormKindRow value={value} onChange={setValue} />;
  },
};
