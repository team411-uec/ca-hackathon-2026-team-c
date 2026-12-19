import { Pressable, Text, TextInput, View } from 'react-native';

import colors from '@/theme/colors';

type TeaSearchBarProps = {
  value: string;
  onChangeText: (text: string) => void;
  /** 「検索」を押したとき、またはキーボードの検索キーを押したとき */
  onSubmit: () => void;
  placeholder?: string;
  className?: string;
};

/** 茶葉の名前・メーカーを入れる欄と「検索」（Figma の茶葉検索画面の検索欄） */
export function TeaSearchBar({
  value,
  onChangeText,
  onSubmit,
  placeholder = '茶葉の名前・メーカー',
  className = '',
}: TeaSearchBarProps) {
  const empty = value.trim() === '';

  return (
    <View className={`flex-row items-end gap-3 border-b border-divider pb-1 ${className}`}>
      <TextInput
        value={value}
        onChangeText={onChangeText}
        onSubmitEditing={() => !empty && onSubmit()}
        placeholder={placeholder}
        placeholderTextColor={colors.muted}
        returnKeyType="search"
        autoCorrect={false}
        accessibilityLabel="茶葉を探す"
        className="flex-1 py-1 font-mincho text-subtitle text-ink outline-none"
      />
      <Pressable
        onPress={onSubmit}
        disabled={empty}
        hitSlop={8}
        accessibilityRole="button"
        accessibilityLabel="検索"
        accessibilityState={{ disabled: empty }}
        className={`mb-1 border-b border-ink active:opacity-60 ${empty ? 'opacity-40' : ''}`}
      >
        <Text className="font-mincho text-option text-ink">検索</Text>
      </Pressable>
    </View>
  );
}
