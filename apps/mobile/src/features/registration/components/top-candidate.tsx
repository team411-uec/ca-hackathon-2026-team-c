import { Text, View } from 'react-native';

import { UnderlineButton } from '@/components/ui/underline-button';

type TopCandidateProps = {
  /** 茶葉の名前 */
  name: string;
  maker?: string | null;
  /** 香り（例: ベルガモット）。teas の flavor_name（フレーバーの種類）を出す */
  aroma?: string | null;
  /** 特徴（例: 柑橘系の爽やかな香り） */
  feature?: string | null;
  /** 「詳しく見る」を押したとき。渡さなければ出さない */
  onPressDetail?: () => void;
  /** 「これを選ぶ」を押したとき */
  onSelect: () => void;
  className?: string;
};

/** いちばん似ている茶葉の候補と、詳しく見る・これを選ぶ（Figma の候補の選択画面「最有力候補」） */
export function TopCandidate({
  name,
  maker,
  aroma,
  feature,
  onPressDetail,
  onSelect,
  className = '',
}: TopCandidateProps) {
  return (
    <View className={className}>
      <Text className="font-mincho text-body text-muted">最有力候補</Text>
      <Text className="mt-1 font-mincho-bold text-stat text-ink">{name}</Text>
      <View className="mt-2 gap-1.5">
        {maker && <Text className="font-mincho text-body text-ink">メーカー：{maker}</Text>}
        {aroma && <Text className="font-mincho text-body text-ink">香り：{aroma}</Text>}
        {feature && <Text className="font-mincho text-note text-muted">特徴：{feature}</Text>}
      </View>
      <View className="mt-3 flex-row items-end justify-between">
        {onPressDetail ? <UnderlineButton title="詳しく見る" onPress={onPressDetail} /> : <View />}
        <UnderlineButton title="これを選ぶ ›" onPress={onSelect} />
      </View>
      <View className="mt-2 h-px bg-divider" />
    </View>
  );
}
