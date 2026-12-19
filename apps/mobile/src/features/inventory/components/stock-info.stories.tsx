import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { fn } from 'storybook/test';

import { type Container, ContainerPicker } from './container-picker';
import { StockInfo } from './stock-info';

const meta = {
  component: StockInfo,
  args: {
    remainingCups: 12,
    remainingGrams: 36,
    gramsPerCup: 3,
    openedOn: '2026-12-01',
    container: 'can',
  },
} satisfies Meta<typeof StockInfo>;

export default meta;

type Story = StoryObj<typeof meta>;

/** 茶葉の情報で見るとき（保存情報／閲覧） */
export const View: Story = {};

/** 押して変えられるとき（保存情報／編集） */
export const Editable: Story = {
  args: { onPressOpenedOn: fn(), onPressContainer: fn() },
};

export const Unset: Story = {
  args: { openedOn: null, container: null, onPressOpenedOn: fn(), onPressContainer: fn() },
};

/** 保存容器を押すと選択のシートが開き、選ぶと表示が変わる */
export const WithContainerPicker: Story = {
  render: (args) => {
    const [visible, setVisible] = useState(false);
    const [container, setContainer] = useState<Container | null>('can');
    return (
      <>
        <StockInfo
          {...args}
          container={container}
          onPressOpenedOn={fn()}
          onPressContainer={() => setVisible(true)}
        />
        <ContainerPicker
          visible={visible}
          value={container}
          onSelect={setContainer}
          onClose={() => setVisible(false)}
        />
      </>
    );
  },
};
