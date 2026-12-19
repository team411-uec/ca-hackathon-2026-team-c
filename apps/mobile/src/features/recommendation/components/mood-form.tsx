import { useEffect, useState } from 'react';
import { AccessibilityInfo, View, Text } from 'react-native';
import { Image } from 'expo-image';
import { Button } from '@/components/ui/button';
import { SectionHeading } from '@/components/ui/section-heading';
import { UnderlineButton } from '@/components/ui/underline-button';
import colors from '@/theme/colors';
import type { Conditions } from '../types';
import {
  MOODS,
  TEMPERATURES,
  MILKS,
  MoodChoices,
  type Mood,
  type Temperature,
} from './mood-choices';
import { MoodStepHeader } from './mood-step-header';
import { RecommendationLayout } from './recommendation-layout';

type Props = {
  initialMood?: Mood;
  initialTemperature?: Temperature;
  busy?: boolean;
  onBack: () => void;
  onSubmit: (value: Conditions) => void;
};

export function MoodForm({
  initialMood,
  initialTemperature,
  busy = false,
  onBack,
  onSubmit,
}: Props) {
  const [mood, setMood] = useState(initialMood);
  const [temperature, setTemperature] = useState(initialTemperature);
  useEffect(() => {
    // accessibilityLiveRegion は Android にしか効かないので、iOS にも伝える
    if (busy) AccessibilityInfo.announceForAccessibility('今日のおすすめを考えています');
  }, [busy]);
  const step = !mood ? 1 : !temperature ? 2 : 3;
  const selected = [...MOODS, ...TEMPERATURES]
    .filter((o) => o.key === mood || o.key === temperature)
    .map((o) => o.label);
  const back = () => {
    if (temperature) setTemperature(undefined);
    else if (mood) setMood(undefined);
    else onBack();
  };
  return (
    <RecommendationLayout>
      <SectionHeading title="今日の気分は？" className="-ml-4" />
      {busy ? (
        <View accessibilityLiveRegion="polite" className="mt-8">
          <Button
            title="今日のおすすめ再編中"
            subTitle="おすすめを変える"
            className="-ml-3 mr-4"
            isLoading
          />
          <View className="mt-24 pl-3 flex-row items-end gap-6">
            <Image
              source={require('@/assets/images/recommendation/reload.svg')}
              style={{ width: 100, height: 100 }}
              tintColor={colors.ink}
            />
            <Text className="font-mincho text-lead text-ink flex-1 border-b border-ink">
              Now Loading...
            </Text>
          </View>
        </View>
      ) : (
        <>
          <MoodStepHeader
            className="px-4 mt-6"
            step={step}
            total={3}
            question={step === 2 ? 'ホット？アイス？' : step === 3 ? 'ミルクは入れる？' : undefined}
            selected={selected}
          />
          <View className={step === 1 ? 'mt-6' : 'mt-8'}>
            {!mood ? (
              <MoodChoices key="mood" options={MOODS} onSelect={setMood} />
            ) : !temperature ? (
              <MoodChoices key="temperature" options={TEMPERATURES} onSelect={setTemperature} />
            ) : (
              <MoodChoices
                key="milk"
                options={MILKS}
                onSelect={(milk) => onSubmit({ mood, temperature, milk })}
              />
            )}
          </View>
          <UnderlineButton title="もどる" className="mt-8" onPress={back} />
        </>
      )}
    </RecommendationLayout>
  );
}
