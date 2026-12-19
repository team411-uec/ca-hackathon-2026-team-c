import { Pressable, Text, TextInput, View, type TextInputProps } from 'react-native';

import colors from '@/theme/colors';

type FormTextRowProps = Omit<TextInputProps, 'className' | 'style'> & {
  label: string;
  /**
   * inline : 見出しを左、入力を右寄せで1行に並べる（メーカー・産地など）
   * stacked: 見出しの下に大きな入力を置く（茶葉の名称）
   */
  layout?: 'inline' | 'stacked';
  className?: string;
};

/** 下に区切り線がある入力の行（Figma の手入力追加） */
export function FormTextRow({
  label,
  layout = 'inline',
  className = '',
  ...inputProps
}: FormTextRowProps) {
  const stacked = layout === 'stacked';

  return (
    <View
      className={`border-b border-divider ${stacked ? 'pb-1.5' : 'flex-row items-center gap-4 py-3'} ${className}`}
    >
      <Text className="font-mincho text-body text-ink">{label}</Text>
      <TextInput
        {...inputProps}
        placeholderTextColor={colors.muted}
        accessibilityLabel={label}
        className={`flex-1 font-mincho text-ink outline-none ${stacked ? 'mt-0.5 py-0.5 text-subtitle' : 'py-0 text-right text-body'}`}
      />
    </View>
  );
}

type FormSelectRowProps = {
  label: string;
  /** 選んだ値。まだ選んでいなければ undefined（placeholder を出す） */
  value?: string;
  placeholder?: string;
  onPress: () => void;
  className?: string;
};

/** 押すと選択肢を開く行。「香り … 選択する ›」（Figma の手入力追加） */
export function FormSelectRow({
  label,
  value,
  placeholder = '選択する',
  onPress,
  className = '',
}: FormSelectRowProps) {
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={`${label} ${value ?? '未選択'}`}
      className={`flex-row items-center gap-4 py-3 active:opacity-60 ${className}`}
    >
      <Text className="font-mincho text-body text-ink">{label}</Text>
      <Text
        className={`flex-1 text-right font-mincho text-body ${value ? 'text-ink' : 'text-muted'}`}
        numberOfLines={1}
      >
        {value ?? placeholder} ›
      </Text>
    </Pressable>
  );
}
