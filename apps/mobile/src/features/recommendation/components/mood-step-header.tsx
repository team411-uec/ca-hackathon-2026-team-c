import { Text, View } from 'react-native';

type MoodStepHeaderProps = {
  /** いまのステップ（1 から） */
  step: number;
  total: number;
  /** ステップの問い（例: ホット？アイス？）。STEP1 は大見出しが問いなので渡さない */
  question?: string;
  /** これまでに選んだもの（例: すっきり、ホット） */
  selected?: string[];
  className?: string;
};

/** 問い・「2 / 3 ●●○」・これまでの選択（Figma のリコメンド画面のステップ表示とチップ） */
export function MoodStepHeader({
  step,
  total,
  question,
  selected = [],
  className = '',
}: MoodStepHeaderProps) {
  return (
    <View className={className}>
      <View className="flex-row items-center justify-between">
        <Text className="flex-1 font-mincho text-subtitle text-ink">{question ?? ''}</Text>
        <View
          className="flex-row items-center gap-2"
          accessibilityRole="progressbar"
          accessibilityLabel={`ステップ ${step} / ${total}`}
          accessibilityValue={{ min: 0, max: total, now: step, text: `${step} / ${total}` }}
        >
          <Text className="font-mincho text-tag text-ink">
            {step} / {total}
          </Text>
          {Array.from({ length: total }, (_, i) => (
            <View
              key={i}
              className={`h-2.5 w-2.5 rounded-full border border-ink ${i < step ? 'bg-ink' : ''}`}
            />
          ))}
        </View>
      </View>
      {selected.length > 0 && (
        <View className="mt-3 flex-row flex-wrap gap-2">
          {selected.map((label) => (
            <View key={label} className="rounded-[14px] border border-ink bg-paper px-3 py-1">
              <Text className="font-mincho text-tag text-ink">{label}</Text>
            </View>
          ))}
        </View>
      )}
    </View>
  );
}
