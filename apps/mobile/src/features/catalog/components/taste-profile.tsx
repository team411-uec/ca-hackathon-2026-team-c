import { Text, View } from 'react-native';

import { TasteScaleRow, type TasteLevel } from '@/components/ui/taste-scale-row';

// TODO: 仮の部品。茶葉ごとのコク・渋み・甘みは、いまの teas にも docs/spec.md にもない。
// 好みの仕様を直す別の PR（Issue #57 と一緒に決める）で、茶葉側にも持つかを決める

type TasteProfileProps = {
  /** 香り（例: 花・果実）。分からなければ null */
  aroma?: string | null;
  body?: TasteLevel | null;
  astringency?: TasteLevel | null;
  sweetness?: TasteLevel | null;
  className?: string;
};

/** 味の特徴の見出しと、香り・コク・渋み・甘み（Figma の茶葉の情報「味の特徴」）。表示だけ */
export function TasteProfile({
  aroma,
  body,
  astringency,
  sweetness,
  className = '',
}: TasteProfileProps) {
  return (
    <View className={className}>
      <Text className="font-mincho-bold text-lead text-ink" accessibilityRole="header">
        味の特徴
      </Text>
      <View className="mt-1 gap-2.5">
        <View className="flex-row items-center">
          <Text className="w-[115px] font-mincho text-body text-ink">香り</Text>
          <Text className="flex-1 font-mincho text-subtitle text-ink">{aroma || '—'}</Text>
        </View>
        <TasteScaleRow label="コク" value={body} />
        <TasteScaleRow label="渋み" value={astringency} />
        <TasteScaleRow label="甘み" value={sweetness} />
      </View>
    </View>
  );
}
