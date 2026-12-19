import { Pressable, Text, View } from 'react-native';

import type { TeaFormKind } from '../logic/new-tea';

const OPTIONS: { value: TeaFormKind; label: string }[] = [
  { value: 'leaf', label: 'リーフ' },
  { value: 'teabag', label: 'ティーバッグ' },
];

type TeaFormKindRowProps = {
  value: TeaFormKind | null;
  onChange: (value: TeaFormKind) => void;
  className?: string;
};

// TODO: Figma の手入力追加にはない行。teas の form は必須なので、仮に「形状」の行を足している。Figma に描いてもらったら合わせる
/** 「形状 リーフ ／ ティーバッグ」の行。選んでいるほうに下線を引く */
export function TeaFormKindRow({ value, onChange, className = '' }: TeaFormKindRowProps) {
  return (
    <View
      className={`flex-row items-center gap-4 border-b border-divider py-3 ${className}`}
      accessibilityRole="radiogroup"
      accessibilityLabel="形状"
    >
      <Text className="font-mincho text-body text-ink">形状</Text>
      <View className="flex-1 flex-row justify-end gap-6">
        {OPTIONS.map((option) => {
          const selected = option.value === value;
          return (
            <Pressable
              key={option.value}
              onPress={() => onChange(option.value)}
              hitSlop={8}
              accessibilityRole="radio"
              accessibilityLabel={option.label}
              accessibilityState={{ checked: selected }}
              className="active:opacity-60"
            >
              <Text
                className={`font-mincho text-body ${selected ? 'border-b border-ink text-ink' : 'text-muted'}`}
              >
                {option.label}
              </Text>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}
