import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { fn } from 'storybook/test';

import { StarRating } from './star-rating';

const meta = {
  component: StarRating,
  args: { value: 4 },
} satisfies Meta<typeof StarRating>;

export default meta;

type Story = StoryObj<typeof meta>;

/** 茶葉の情報画面の「あなたの評価」 */
export const ReadOnly: Story = {};

/** 星を押して評価を選ぶ */
export const Editable: Story = {
  args: { value: 0, onChange: fn() },
  render: function Render(args) {
    const [value, setValue] = useState(args.value);
    return (
      <StarRating
        {...args}
        value={value}
        onChange={(next) => {
          setValue(next);
          args.onChange?.(next);
        }}
      />
    );
  },
};

export const Small: Story = { args: { value: 3, size: 20 } };
