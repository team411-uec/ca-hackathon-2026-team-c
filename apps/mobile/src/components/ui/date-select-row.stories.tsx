import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { View } from 'react-native';
import { fn } from 'storybook/test';

import { DateSelectRow } from './date-select-row';
import { FormSelectRow } from './form-row';

const meta = {
  component: DateSelectRow,
  args: { label: '開封日（任意）', value: null, onChange: fn(), maximumDate: new Date() },
  // 選んだ日付が行に出るように、値を story の中で持つ
  render: function Render(args) {
    const [value, setValue] = useState(args.value);
    return (
      <DateSelectRow
        {...args}
        value={value}
        onChange={(next) => {
          setValue(next);
          args.onChange(next);
        }}
      />
    );
  },
} satisfies Meta<typeof DateSelectRow>;

export default meta;

type Story = StoryObj<typeof meta>;

/** 未設定（「未設定 ›」） */
export const Empty: Story = {};

/** 日付を選んだあと。シートの「未設定に戻す」で空に戻せる */
export const Selected: Story = { args: { value: '2026-12-01' } };

/** 残量の入力と同じ並び（開封日の下に保存容器） */
export const AmountScreenLayout: Story = {
  render: function Render(args) {
    const [value, setValue] = useState<string | null>(null);
    return (
      <View>
        <DateSelectRow {...args} className="border-t" value={value} onChange={setValue} />
        <FormSelectRow
          className="border-b border-divider"
          label="保存容器（任意）"
          placeholder="未設定"
          onPress={fn()}
        />
      </View>
    );
  },
};
