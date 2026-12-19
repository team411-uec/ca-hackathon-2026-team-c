import type { Meta, StoryObj } from '@storybook/react-native';
import { useState, useEffect } from 'react';
import { View } from 'react-native';
import { fn } from 'storybook/test';
import { HomeContent } from './home-content';
import { MoodForm } from './mood-form';
import { MILKS, MOODS, TEMPERATURES } from './mood-choices';
import type { Conditions, Suggestion } from '../types';

const examples: Suggestion[] = [
  {
    teaId: 'sample',
    name: 'アールグレイ',
    reason: 'ベルガモットの香りで気分転換。',
    drink: 'ホット・ストレート',
    brew: '熱湯で3分',
    inStock: true,
  },
  {
    name: 'ウバ',
    reason: 'すっきりした渋みを楽しめます。',
    drink: 'ミルクティー',
    brew: '熱湯で4分',
    inStock: false,
  },
];

/** 選んだ条件を反映した、表示確認用の例 */
function previewSuggestions({ mood, temperature, milk }: Conditions): Suggestion[] {
  const moodLabel = MOODS.find((o) => o.key === mood)?.label;
  const drink = [...TEMPERATURES, ...MILKS]
    .filter((o) => o.key === temperature || o.key === milk)
    .map((o) => o.label)
    .join('・');
  return [
    {
      ...examples[0],
      teaId: 'sample-2',
      name: 'ダージリン',
      reason: `「${moodLabel}」を選んだ日の一杯に。`,
      drink,
    },
    { ...examples[1], drink },
  ];
}

function Flow({
  start,
  onTea,
}: {
  start:
    | 'home'
    | 'mood'
    | 'temperature'
    | 'milk'
    | 'loading'
    | 'limit'
    | 'empty'
    | 'home-loading'
    | 'home-error';
  onTea: (id: string) => void;
}) {
  const [selecting, setSelecting] = useState(
    !['home', 'limit', 'empty', 'home-loading', 'home-error'].includes(start),
  );
  const [pending, setPending] = useState<Conditions>();
  const [result, setResult] = useState<Conditions>();
  useEffect(() => {
    if (!pending) return;
    const timer = setTimeout(() => {
      setResult(pending);
      setSelecting(false);
      setPending(undefined);
    }, 800);
    return () => clearTimeout(timer);
  }, [pending]);
  return (
    <View style={{ width: 393, height: 794 }}>
      {selecting ? (
        <MoodForm
          initialMood={start === 'temperature' || start === 'milk' ? 'refreshing' : undefined}
          initialTemperature={start === 'milk' ? 'hot' : undefined}
          busy={!!pending || start === 'loading'}
          onSubmit={setPending}
          onBack={() => setSelecting(false)}
        />
      ) : (
        <HomeContent
          items={
            result
              ? previewSuggestions(result)
              : start === 'empty' || start === 'home-loading'
                ? []
                : examples
          }
          canRefresh={!result && start !== 'limit'}
          isLoading={start === 'home-loading'}
          error={start === 'home-error' ? new TypeError('Network request failed') : null}
          onChange={() => setSelecting(true)}
          onTea={onTea}
        />
      )}
    </View>
  );
}
const meta = {
  component: Flow,
  args: { start: 'home', onTea: fn() },
} satisfies Meta<typeof Flow>;
export default meta;
type Story = StoryObj<typeof meta>;
export const Home: Story = {};
export const StepOne: Story = { args: { start: 'mood' } };
export const StepTwo: Story = { args: { start: 'temperature' } };
export const StepThree: Story = { args: { start: 'milk' } };
export const Loading: Story = { args: { start: 'loading' } };
export const Limit: Story = { args: { start: 'limit' } };
export const Empty: Story = { args: { start: 'empty' } };
/** ホームの読み込み中（スピナー） */
export const HomeLoading: Story = { args: { start: 'home-loading' } };
/** ホームの読み込みに失敗（候補を隠して、再試行を出す） */
export const HomeError: Story = { args: { start: 'home-error' } };
