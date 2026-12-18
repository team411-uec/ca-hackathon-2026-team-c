import { Pressable, Text, View } from 'react-native';

// TODO: 仮の部品。茶葉ごとのコク・渋み・甘みは、いまの teas にも docs/spec.md にもない。
// 好みの仕様を直す別の PR（Issue #57 と一緒に決める）で、茶葉側にも持つかを決める

const LEVELS = [1, 2, 3] as const;

export type TasteLevel = (typeof LEVELS)[number];

type TasteScaleRowProps = {
  /** 項目名（例: コク） */
  label: string;
  /** 段階。分からなければ undefined */
  value?: TasteLevel | null;
  /** 渡さなければ表示だけ */
  onChange?: (value: TasteLevel) => void;
  className?: string;
};

/**
 * 「コク ○ ● ○」の1行。茶葉の味の特徴を3段階で表す
 * （Figma の茶葉の情報・手入力追加）。設定画面の好みの選択は、両端の言葉がある PreferenceScale を使う
 */
export function TasteScaleRow({ label, value, onChange, className = '' }: TasteScaleRowProps) {
  const editable = onChange !== undefined;

  return (
    <View
      className={`flex-row items-center ${className}`}
      accessible={!editable}
      accessibilityRole={editable ? 'radiogroup' : 'text'}
      accessibilityLabel={editable ? label : `${label} ${value ? `3段階中${value}` : '未設定'}`}
    >
      <Text className="w-[115px] font-mincho text-body text-ink">{label}</Text>
      <View className="flex-1 flex-row justify-between">
        {LEVELS.map((level) => {
          const selected = level === value;
          const dot = `h-[18px] w-[18px] rounded-full border border-ink ${selected ? 'bg-ink' : ''}`;
          return editable ? (
            <Pressable
              key={level}
              onPress={() => onChange(level)}
              hitSlop={14}
              accessibilityRole="radio"
              accessibilityLabel={`${label} ${level}（3段階）`}
              accessibilityState={{ checked: selected }}
              className={`${dot} active:opacity-60`}
            />
          ) : (
            <View key={level} className={dot} />
          );
        })}
      </View>
    </View>
  );
}
