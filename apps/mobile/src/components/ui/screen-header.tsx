import { Pressable, Text, View } from 'react-native';

type ScreenHeaderProps = {
  /** 画面の見出し */
  title: string;
  /** 見出しの下の説明 */
  description?: string;
  /** 「‹ 戻る」を押したとき（ないとき非表示） */
  onBack?: () => void;
  className?: string;
};

/**
 * 画面の上の見出し・戻る・説明・区切り線
 */
export function ScreenHeader({ title, description, onBack, className = '' }: ScreenHeaderProps) {
  return (
    <View className={className}>
      <View className="flex-row items-center justify-between">
        <Text className="flex-1 font-mincho text-button text-ink" accessibilityRole="header">
          {title}
        </Text>
        {onBack && (
          <Pressable
            onPress={onBack}
            hitSlop={12}
            accessibilityRole="button"
            accessibilityLabel="戻る"
            className="active:opacity-60"
          >
            <Text className="font-mincho text-body text-ink">‹ 戻る</Text>
          </Pressable>
        )}
      </View>
      {description && (
        <Text className="mt-1.5 font-mincho text-body text-muted">{description}</Text>
      )}
      <View className={`h-px bg-divider ${description ? 'mt-2' : 'mt-1.5'}`} />
    </View>
  );
}
