import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { View } from 'react-native';
import { fn } from 'storybook/test';

import { type PreferenceLevel, PreferenceScale } from './preference-scale';

const meta = {
  component: PreferenceScale,
  args: {
    label: 'コク',
    minLabel: '軽やか',
    maxLabel: '濃厚',
    value: 2,
    onChange: fn(),
  },
} satisfies Meta<typeof PreferenceScale>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const Unselected: Story = { args: { value: undefined } };

/** 設定画面と同じく3つ並べ、押すと選び直せる */
export const Interactive: Story = {
  render: () => {
    const [body, setBody] = useState<PreferenceLevel>(2);
    const [astringency, setAstringency] = useState<PreferenceLevel>(2);
    const [sweetness, setSweetness] = useState<PreferenceLevel>(2);
    return (
      <View className="gap-6">
        <PreferenceScale
          label="コク"
          minLabel="軽やか"
          maxLabel="濃厚"
          value={body}
          onChange={setBody}
        />
        <PreferenceScale
          label="渋み"
          minLabel="穏やか"
          maxLabel="強い"
          value={astringency}
          onChange={setAstringency}
        />
        <PreferenceScale
          label="甘み"
          minLabel="控えめ"
          maxLabel="豊か"
          value={sweetness}
          onChange={setSweetness}
        />
      </View>
    );
  },
};
