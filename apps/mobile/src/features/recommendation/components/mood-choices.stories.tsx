import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { fn } from 'storybook/test';

import { UnderlineButton } from '@/components/ui/underline-button';

import { MILKS, MOODS, MoodChoices, TEMPERATURES } from './mood-choices';
import { MoodStepHeader } from './mood-step-header';

const meta = {
  component: MoodChoices,
  // 画面の余白を打ち消して、幅いっぱいに置く（Storybook の余白は 16px）
  decorators: [(Story) => <View className="-mx-4">{Story()}</View>],
  args: { options: MOODS, onSelect: fn() },
} satisfies Meta<typeof MoodChoices>;

export default meta;

type Story = StoryObj<typeof meta>;

/** STEP1 気分 */
export const Moods: Story = {};

/** STEP2 ホット/アイス */
export const Temperatures: Story = { args: { options: TEMPERATURES } };

/** STEP3 ミルク */
export const Milks: Story = { args: { options: MILKS } };

/** 3ステップを通して選べる（気分を選ぶ画面と同じ流れ） */
export const ThreeSteps: Story = {
  render: function Render() {
    const steps = [
      { question: undefined, options: MOODS },
      { question: 'ホット？アイス？', options: TEMPERATURES },
      { question: 'ミルクは入れる？', options: MILKS },
    ] as const;
    const [picked, setPicked] = useState<string[]>([]);
    const step = Math.min(picked.length, steps.length - 1);
    const done = picked.length === steps.length;
    const current = steps[step];

    return (
      <View>
        <View className="px-4">
          <Text className="font-mincho text-title text-ink">今日の気分は？</Text>
          <MoodStepHeader
            className="mt-4"
            step={step + 1}
            total={steps.length}
            question={current.question}
            selected={picked
              .slice(0, step)
              .map(
                (key, i) =>
                  steps[i].options.find((o: { key: string }) => o.key === key)?.label ?? key,
              )}
          />
        </View>
        {done ? (
          <Text className="mt-8 px-4 font-mincho text-body text-ink">
            選んだもの：{picked.join(' / ')}
          </Text>
        ) : (
          <MoodChoices<string>
            key={step}
            className="mt-6"
            options={current.options}
            onSelect={(key) => setPicked([...picked, key])}
          />
        )}
        <UnderlineButton
          className="mt-6"
          title="もどる"
          onPress={() => setPicked(picked.slice(0, -1))}
          disabled={picked.length === 0}
        />
      </View>
    );
  },
};
