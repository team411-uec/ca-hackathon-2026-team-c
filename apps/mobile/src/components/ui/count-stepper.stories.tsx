import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { fn } from 'storybook/test';

import { CountStepper } from './count-stepper';

const meta = {
  component: CountStepper,
  args: { value: 3, onChange: fn(), label: '杯数' },
  // 押すと数が変わるように、値を story の中で持つ
  render: function Render(args) {
    const [value, setValue] = useState(args.value);
    return (
      <CountStepper
        {...args}
        value={value}
        onChange={(next) => {
          setValue(next);
          args.onChange(next);
        }}
      />
    );
  },
} satisfies Meta<typeof CountStepper>;

export default meta;

type Story = StoryObj<typeof meta>;

/** ストックを開いたときの「残り杯数」 */
export const Plain: Story = { args: { value: 7, label: '残り杯数' } };

/** 新規茶葉追加画面の杯数 */
export const Boxed: Story = { args: { boxed: true, min: 1 } };

export const AtMinimum: Story = { args: { value: 0 } };
