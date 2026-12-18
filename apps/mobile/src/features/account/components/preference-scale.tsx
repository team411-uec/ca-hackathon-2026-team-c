import { Pressable, Text, View } from 'react-native';

// TODO: 好きな香り8種類・味の好み（コク・渋み・甘み）3段階は Figma に合わせた新しい案で、
// docs/spec.md・docs/er.md・docs/api.md・マイグレーション（flavor_families の check 制約）はまだ古いまま。
// 好みの仕様を直す別の PR（Issue #57 PUT /me/preferences と一緒に決める）が入るまで、保存には使えない

const LEVELS = [1, 2, 3] as const;

export type PreferenceLevel = (typeof LEVELS)[number];

type PreferenceScaleProps = {
  /** 項目名（例: コク） */
  label: string;
  /** 1 の側の言葉（例: 軽やか） */
  minLabel: string;
  /** 3 の側の言葉（例: 濃厚） */
  maxLabel: string;
  /** 選んでいる段階。まだ選んでいなければ undefined */
  value?: PreferenceLevel;
  onChange: (value: PreferenceLevel) => void;
  className?: string;
};

/** 味の好みを3段階から1つ選ぶ（Figma の設定画面「コク・渋み・甘み」） */
export function PreferenceScale({
  label,
  minLabel,
  maxLabel,
  value,
  onChange,
  className = '',
}: PreferenceScaleProps) {
  return (
    <View className={className}>
      <Text className="font-mincho text-subtitle text-ink">{label}</Text>
      <View
        className="flex-row items-center"
        accessibilityRole="radiogroup"
        accessibilityLabel={label}
      >
        <Text className="font-mincho text-body text-ink">{minLabel}</Text>
        <View className="ml-3.5 mr-2 flex-1 flex-row justify-between">
          {LEVELS.map((level) => {
            const selected = level === value;
            return (
              <Pressable
                key={level}
                onPress={() => onChange(level)}
                hitSlop={12}
                accessibilityRole="radio"
                accessibilityLabel={`${label} ${level}（${minLabel}〜${maxLabel}の3段階）`}
                accessibilityState={{ checked: selected }}
                className={`h-6 w-6 rounded-full border border-ink active:opacity-60 ${selected ? 'bg-ink' : ''}`}
              />
            );
          })}
        </View>
        <Text className="font-mincho text-body text-ink">{maxLabel}</Text>
      </View>
    </View>
  );
}
