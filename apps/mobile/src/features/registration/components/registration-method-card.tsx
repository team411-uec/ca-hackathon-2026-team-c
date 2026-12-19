import { Pressable, Text, View } from 'react-native';

type RegistrationMethodCardProps = {
  /** 番号（01，…） */
  number: number;
  /** 登録方法名称 */
  title: string;
  /** 登録方法説明 */
  description: string;
  /** 登録方法の画面へ遷移 */
  onPress: () => void;
  className?: string;
};

/**
 * 番号・登録方法・説明・矢印を並べ、下に区切り線を引いた押せるカード
 */
export function RegistrationMethodCard({
  number,
  title,
  description,
  onPress,
  className = '',
}: RegistrationMethodCardProps) {
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={title}
      accessibilityHint={description}
      className={`active:opacity-60 ${className}`}
    >
      <View className="flex-row pb-8 pt-6">
        <Text className="w-[74px] font-mincho text-numeral text-muted">
          {number.toString().padStart(2, '0')}
        </Text>
        <View className="flex-1 gap-1.5">
          <Text className="font-mincho-bold text-heading text-ink">{title}</Text>
          <Text className="font-mincho text-body text-muted">{description}</Text>
        </View>
        <Text className="absolute right-[7px] top-[11px] font-mincho text-button text-ink">›</Text>
      </View>
      <View className="h-px bg-divider" />
    </Pressable>
  );
}
