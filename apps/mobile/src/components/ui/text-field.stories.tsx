import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { fn } from 'storybook/test';

import { TextField } from './text-field';

const meta = {
  component: TextField,
  args: { label: '名称', value: '', onChangeText: fn(), placeholder: 'アールグレイ' },
  // 打った文字が残るように、値を story の中で持つ
  render: function Render(args) {
    const [value, setValue] = useState(args.value ?? '');
    return (
      <TextField
        {...args}
        value={value}
        onChangeText={(next) => {
          setValue(next);
          args.onChangeText?.(next);
        }}
      />
    );
  },
} satisfies Meta<typeof TextField>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Empty: Story = {};

export const Filled: Story = { args: { label: '産地', value: 'スリランカ' } };

export const Multiline: Story = {
  args: { label: 'メモ', multiline: true, placeholder: '気づいたことを書く' },
};

export const WithError: Story = { args: { error: '名称を入れてください' } };
