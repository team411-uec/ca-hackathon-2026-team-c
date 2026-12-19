import { Text, View } from 'react-native';

import { UnderlineButton } from '@/components/ui/underline-button';

import { TimerCard } from './timer-card';

type SteepCompleteProps = {
  teaName: string;
  /** 蒸らした時間（秒） */
  total: number;
  onBackToStock: () => void;
  /** 「評価する」を押したとき（ないとき非表示） */
  onRate?: () => void;
  className?: string;
};

/** 蒸らし終わったときの円・案内・「ストックに戻る」（Figma の蒸らし完了画面） */
export function SteepComplete({
  teaName,
  total,
  onBackToStock,
  onRate,
  className = '',
}: SteepCompleteProps) {
  return (
    <View className={`items-center ${className}`} accessibilityLiveRegion="polite">
      <TimerCard teaName={teaName} remaining={0} total={total} status="COMPLETE" />
      <Text className="mt-5 text-center font-mincho text-option text-ink">
        茶葉を取り出してください
      </Text>
      <View className="mt-3 flex-row justify-center gap-6">
        {onRate && <UnderlineButton title="評価する" onPress={onRate} />}
        <UnderlineButton title="ストックに戻る" onPress={onBackToStock} />
      </View>
    </View>
  );
}
