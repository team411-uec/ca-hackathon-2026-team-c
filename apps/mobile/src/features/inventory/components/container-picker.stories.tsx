import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { Pressable, Text } from 'react-native';
import { fn } from 'storybook/test';

import { type Container, ContainerPicker, containerLabel } from './container-picker';

const meta = {
  component: ContainerPicker,
  args: {
    visible: true,
    value: null,
    onSelect: fn(),
    onClose: fn(),
  },
} satisfies Meta<typeof ContainerPicker>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Open: Story = {};

/** 「保存容器（任意）」の行を押すと開く
 * 選ぶと行の値が変わる
 */
export const Interactive: Story = {
  render: () => {
    const [visible, setVisible] = useState(false);
    const [value, setValue] = useState<Container | null>(null);
    return (
      <>
        <Pressable
          onPress={() => setVisible(true)}
          accessibilityRole="button"
          className="flex-row justify-between border-b border-rule py-2"
        >
          <Text className="font-mincho text-body text-ink">保存容器（任意）</Text>
          <Text className="font-mincho text-body text-muted">{containerLabel(value)} ›</Text>
        </Pressable>
        <ContainerPicker
          visible={visible}
          value={value}
          onSelect={setValue}
          onClose={() => setVisible(false)}
        />
      </>
    );
  },
};
