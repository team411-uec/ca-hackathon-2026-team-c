import { Pressable, Text, View } from 'react-native';

import type { Destination } from '../logic/tea-edit';

const OPTIONS: { value: Destination; label: string }[] = [
  { value: 'note', label: '自分用メモ' },
  { value: 'shared', label: 'みんなの情報' },
];

type DestinationToggleProps = {
  /** 項目名（読み上げ用） */
  label: string;
  value: Destination;
  onChange: (value: Destination) => void;
  className?: string;
};

/** 項目の保存先を選ぶ2択（自分用メモ／みんなの茶葉情報） */
export function DestinationToggle({
  label,
  value,
  onChange,
  className = '',
}: DestinationToggleProps) {
  return (
    <View
      className={`flex-row gap-4 ${className}`}
      accessibilityRole="radiogroup"
      accessibilityLabel={`${label}の保存先`}
    >
      {OPTIONS.map((option) => {
        const selected = option.value === value;
        return (
          <Pressable
            key={option.value}
            onPress={() => onChange(option.value)}
            hitSlop={8}
            accessibilityRole="radio"
            accessibilityLabel={option.label}
            accessibilityState={{ selected }}
            className="flex-row items-center gap-1.5 active:opacity-60"
          >
            <View
              className={`h-3.5 w-3.5 rounded-full border border-ink ${selected ? 'bg-ink' : ''}`}
            />
            <Text className="font-mincho text-caption text-ink">{option.label}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}
