import type { ComponentRef, Ref } from 'react';
import { Pressable, Text, TextInput, View, type TextInputProps } from 'react-native';

import colors from '@/theme/colors';

/** FormTextRow の入力欄を操作するための参照（focus() など） */
export type FormTextInputHandle = ComponentRef<typeof TextInput>;

type FormTextRowProps = Omit<TextInputProps, 'className' | 'style'> & {
  label: string;
  /**
   * inline : 見出しを左、入力を右寄せで1行に並べる（メーカー・産地など）
   * stacked: 見出しの下に大きな入力を置く（茶葉の名称）
   */
  layout?: 'inline' | 'stacked';
  /** 「次へ」で次の欄に移すときなどに、入力欄を受け取る */
  ref?: Ref<FormTextInputHandle>;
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
        // 縦に並べるときに flex-1 を付けると、高さが 0 につぶれて入力欄が隠れる。
        // 入力欄には text-body（行の高さ 24px 付き）を使わず、字の大きさだけ 20px にする。行の高さを付けると、
        // 日本語の変換中と確定後で文字の縦の位置がずれる（実機で確認）。
        // 高さは固定する。決めないと、日本語の変換中（下線が付く間）だけ文字の高さが変わり、行が伸び縮みする。
        // 文字の高さぴったりに固定すると、変換中の文字がはみ出して上にずれるので、入力欄は上下に 4px ずつ大きくし、
        // 負のマージンで引いて、行の高さは文字の高さのままにする
        className={`font-mincho text-ink outline-none ${stacked ? '-mt-0.5 -mb-1 h-10 py-0 text-subtitle' : '-my-1 h-8 flex-1 py-0 text-right text-[20px]'}`}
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
