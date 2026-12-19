import { Pressable, Text, View } from 'react-native';

import { SectionHeading } from '@/components/ui/section-heading';

export type RecommendedTea = { id: string; name: string };

type RecommendationCardProps = {
  teas: RecommendedTea[];
  /** 茶葉を押したとき。茶葉の詳細へ移る */
  onPressTea: (teaId: string) => void;
  title?: string;
  /** 見出しを出さず、茶葉の行だけを出すとき false */
  showTitle?: boolean;
  /** 見出しの下線を左の壁から引くための負のマージンなど */
  className?: string;
};

/** 見出しと、おすすめの茶葉の一覧（Figma のホーム画面「本日のおすすめ」） */
export function RecommendationCard({
  teas,
  onPressTea,
  title = '本日のおすすめ',
  showTitle = true,
  className = '',
}: RecommendationCardProps) {
  return (
    <View className={`gap-3 ${className}`}>
      {showTitle && <SectionHeading title={title} />}
      <View className="gap-1 pl-6">
        {teas.map((tea) => (
          <Pressable
            key={tea.id}
            onPress={() => onPressTea(tea.id)}
            accessibilityRole="button"
            accessibilityLabel={tea.name}
            className="self-start active:opacity-60"
          >
            <Text className="font-mincho text-button text-ink">・{tea.name}</Text>
          </Pressable>
        ))}
      </View>
    </View>
  );
}
