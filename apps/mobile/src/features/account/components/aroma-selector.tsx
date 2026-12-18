import { Pressable, Text, View } from 'react-native';

// TODO: 好きな香り8種類・味の好み（コク・渋み・甘み）3段階は Figma に合わせた新しい案で、
// docs/spec.md・docs/er.md・docs/api.md・マイグレーション（flavor_families の check 制約）はまだ古いまま。
// 好みの仕様を直す別の PR（Issue #57 PUT /me/preferences と一緒に決める）が入るまで、保存には使えない

/** 好きな香りの選択肢。並びは画面の表示順 */
export const AROMAS = [
  { key: 'floral', label: '花' },
  { key: 'fruity', label: '果実' },
  { key: 'honey', label: '蜜' },
  { key: 'green', label: '若葉' },
  { key: 'roasty', label: '香ばしさ' },
  { key: 'smoky', label: '燻製' },
  { key: 'spicy', label: 'スパイス' },
  { key: 'woody', label: '木' },
] as const;

export type AromaKey = (typeof AROMAS)[number]['key'];

// NativeWind はクラス名を文字列のまま探すので、色のクラスは組み立てずに書き切る
const BAR_CLASS: Record<AromaKey, string> = {
  floral: 'bg-aroma-floral',
  fruity: 'bg-aroma-fruity',
  honey: 'bg-aroma-honey',
  green: 'bg-aroma-green',
  roasty: 'bg-aroma-roasty',
  smoky: 'bg-aroma-smoky',
  spicy: 'bg-aroma-spicy',
  woody: 'bg-aroma-woody',
};

type AromaSelectorProps = {
  /** 選んでいる香り */
  value: AromaKey[];
  onChange: (value: AromaKey[]) => void;
  className?: string;
};

/**
 * 好きな香りを複数選ぶ（Figma の設定画面「香り」）。
 * 色の帯と名前を4列に並べ、選んでいないものは薄く出す
 */
export function AromaSelector({ value, onChange, className = '' }: AromaSelectorProps) {
  const toggle = (key: AromaKey) =>
    onChange(value.includes(key) ? value.filter((k) => k !== key) : [...value, key]);

  return (
    <View className={`flex-row flex-wrap gap-y-7 ${className}`}>
      {AROMAS.map(({ key, label }) => {
        const selected = value.includes(key);
        return (
          <Pressable
            key={key}
            onPress={() => toggle(key)}
            accessibilityRole="checkbox"
            accessibilityLabel={label}
            accessibilityState={{ checked: selected }}
            className="w-1/4 items-center active:opacity-60"
          >
            <View className={`items-center gap-1.5 ${selected ? '' : 'opacity-35'}`}>
              <View className={`h-[9px] w-16 ${BAR_CLASS[key]}`} />
              <Text className="font-mincho text-body text-ink">{label}</Text>
            </View>
          </Pressable>
        );
      })}
    </View>
  );
}
