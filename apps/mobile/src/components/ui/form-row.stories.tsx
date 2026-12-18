import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { View } from 'react-native';
import { fn } from 'storybook/test';

import { FormSelectRow, FormTextRow } from './form-row';
import { ScreenHeader } from './screen-header';
import { TasteScaleRow, type TasteLevel } from './taste-scale-row';
import { UnderlineButton } from './underline-button';

const meta = {
  component: FormTextRow,
  args: { label: 'メーカー', placeholder: 'メーカー名' },
} satisfies Meta<typeof FormTextRow>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Inline: Story = {};

export const Stacked: Story = {
  args: { label: '茶葉の名称', placeholder: '商品名を入力', layout: 'stacked' },
};

export const Select: Story = {
  render: () => <FormSelectRow label="香り" onPress={fn()} />,
};

/** 手入力追加の画面と同じ並び */
export const ManualEntryLayout: Story = {
  render: function Render() {
    const [taste, setTaste] = useState<Record<string, TasteLevel | undefined>>({});
    return (
      <View>
        <ScreenHeader title="手入力する" onBack={fn()} />
        <FormTextRow
          className="mt-3"
          label="茶葉の名称"
          placeholder="商品名を入力"
          layout="stacked"
        />
        <FormTextRow label="メーカー" placeholder="メーカー名" />
        <FormTextRow label="産地" placeholder="産地を入力" />
        <FormTextRow label="フレーバー" placeholder="香りの種類" />
        <FormSelectRow className="mt-2" label="香り" onPress={fn()} />
        <View className="gap-2.5 border-b border-divider pb-4">
          {(['コク', '渋み', '甘み'] as const).map((label) => (
            <TasteScaleRow
              key={label}
              label={label}
              value={taste[label]}
              onChange={(v) => setTaste({ ...taste, [label]: v })}
            />
          ))}
        </View>
        <View className="mt-4 flex-row justify-end">
          <UnderlineButton title="残量の入力へ ›" onPress={fn()} />
        </View>
      </View>
    );
  },
};
