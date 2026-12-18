import type { Meta, StoryObj } from '@storybook/react-native';
import { useState, useEffect } from 'react';
import { View } from 'react-native';
import { fn } from 'storybook/test';
import { HomeContent } from './home-content';
import { MoodForm, type Conditions } from './mood-form';
import { examples, previewSuggestions } from '../preview';

function Flow({
  start,
  onTea,
}: {
  start: 'home' | 'mood' | 'temperature' | 'milk' | 'loading' | 'limit' | 'empty';
  onTea: (id: string) => void;
}) {
  const [selecting, setSelecting] = useState(!['home', 'limit', 'empty'].includes(start));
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
          items={result ? previewSuggestions(result) : start === 'empty' ? [] : examples}
          limited={!!result || start === 'limit'}
          onChange={() => setSelecting(true)}
          onTea={onTea}
        />
      )}
    </View>
  );
}
const meta = {
  component: Flow,
  title: 'Features/Recommendation/Flow',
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
