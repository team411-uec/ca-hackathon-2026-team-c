import { Text, View } from 'react-native';

type SectionHeadingProps = {
  title: string;
  /**
   * large : 36px（本日のおすすめ・Tips）
   * medium: 32px（蒸らし中・お茶の情報一覧）
   */
  size?: 'large' | 'medium';
  /**
   * 置く位置を決める。下線を左の壁から引くには、画面の余白を負のマージンで打ち消す
   */
  className?: string;
};

/** 左の壁から文字の少し先まで下線を引いた見出し（本日のおすすめ/Tips） */
export function SectionHeading({ title, size = 'large', className = '' }: SectionHeadingProps) {
  return (
    <View className={`self-start ${className}`} accessibilityRole="header">
      <Text
        className={`font-mincho text-ink pl-6 pr-2 ${size === 'large' ? 'text-title' : 'text-button'}`}
      >
        {title}
      </Text>
      <View className="h-px bg-ink" />
    </View>
  );
}
