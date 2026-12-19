import { ActivityIndicator, Pressable, Text, View } from 'react-native';

import colors from '@/theme/colors';

type UnderlineButtonProps = {
  title: string;
  /**
   * small: 文字の幅に合わせて下線を引く
   * large: 下線を部品の右端まで伸ばす。画面の右の壁まで届かせるには、
   *        部品を右端まで広げ、画面の余白を負のマージンで打ち消す（例: className="ml-36 -mr-6"）
   */
  size?: 'small' | 'large';
  onPress?: () => void;
  disabled?: boolean;
  /** Loading Indicatorを出してdisabledにする */
  isLoading?: boolean;
  className?: string;
};

/** 文字の下に線を引いたボタン */
export function UnderlineButton({
  title,
  size = 'small',
  onPress,
  disabled = false,
  isLoading = false,
  className = '',
}: UnderlineButtonProps) {
  const inactive = disabled || isLoading;
  const large = size === 'large';

  return (
    <Pressable
      onPress={onPress}
      disabled={inactive}
      accessibilityRole="button"
      accessibilityLabel={title}
      accessibilityState={{ disabled: inactive, busy: isLoading }}
      className={`${large ? 'self-stretch' : 'self-start'} ${disabled ? 'opacity-40' : ''} ${className}`}
    >
      {({ pressed }) => (
        <View className={pressed ? 'opacity-60' : ''}>
          <View className={`flex-row items-center ${large ? 'pl-2' : 'px-2.5 pb-1'}`}>
            <Text
              className={`font-mincho text-ink ${large ? 'text-button' : 'text-subtitle'}`}
              numberOfLines={1}
            >
              {title}
            </Text>
            {isLoading && <ActivityIndicator className="ml-2" color={colors.ink} />}
          </View>
          <View className="h-px bg-ink" />
        </View>
      )}
    </Pressable>
  );
}
