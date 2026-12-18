import { Pressable, Text, View } from 'react-native';

import colors from '@/theme/colors';

type MoodBubbleProps = {
  label: string;
  /** 直径 */
  size: number;
  /** 泡の色 */
  color: string;
  /** 明るい泡では文字を黒にする */
  darkText?: boolean;
  /** 文字を大きくする（Figma のホット/アイス・ミルクの泡は 26px、気分の泡は 20px） */
  large?: boolean;
  onPress: () => void;
  disabled?: boolean;
};

/** 押せる丸い泡。左上に光の映り込みがある（Figma のリコメンド画面「Bubble」） */
export function MoodBubble({
  label,
  size,
  color,
  darkText = false,
  large = false,
  onPress,
  disabled = false,
}: MoodBubbleProps) {
  // 映り込みの楕円は、泡の直径に対する割合で置く（Figma: 幅 28%・高さ 16%、左 16%・上 14%）
  const highlight = { width: size * 0.28, height: size * 0.16, left: size * 0.17, top: size * 0.2 };

  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled }}
      className={`items-center justify-center rounded-full active:scale-95 active:opacity-80 ${disabled ? 'opacity-40' : ''}`}
      style={{
        width: size,
        height: size,
        backgroundColor: color,
        boxShadow: `0px 4px 8px ${colors.bubbleShadow}`,
      }}
    >
      <View
        pointerEvents="none"
        className="absolute rounded-full bg-bubbleShine"
        style={{ ...highlight, transform: [{ rotate: '-30deg' }] }}
      />
      <Text
        className={`text-center font-mincho-bold ${large ? 'text-lead' : 'text-body'} ${darkText ? 'text-ink' : 'text-white'}`}
        numberOfLines={1}
        adjustsFontSizeToFit
      >
        {label}
      </Text>
    </Pressable>
  );
}
