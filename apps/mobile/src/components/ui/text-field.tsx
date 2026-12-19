import { useState } from 'react';
import { Text, TextInput, View, type TextInputProps } from 'react-native';

import colors from '@/theme/colors';

type TextFieldProps = Omit<TextInputProps, 'className' | 'style'> & {
  /** 入力欄の上に出す小さな見出し（名称/産地） */
  label: string;
  /** エラーメッセージ */
  error?: string;
  className?: string;
};

/** 茶葉の情報画面の「名称 / アールグレイ」の形をした、下線つきの入力欄 */
export function TextField({
  label,
  error,
  multiline,
  className = '',
  ...inputProps
}: TextFieldProps) {
  const [focused, setFocused] = useState(false);
  // フォーカス中とエラー時は下線を濃くする
  const underline = focused || error ? 'border-ink' : 'border-line';

  return (
    <View className={`gap-1 ${className}`}>
      <Text className="font-mincho text-caption text-ink/60">{label}</Text>
      <TextInput
        {...inputProps}
        multiline={multiline}
        textAlignVertical={multiline ? 'top' : 'center'}
        placeholderTextColor={colors.line}
        accessibilityLabel={label}
        accessibilityHint={error}
        onFocus={(e) => {
          setFocused(true);
          inputProps.onFocus?.(e);
        }}
        onBlur={(e) => {
          setFocused(false);
          inputProps.onBlur?.(e);
        }}
        className={`border-b py-1 font-mincho text-subtitle text-ink outline-ink ${underline} ${multiline ? 'min-h-24' : ''}`}
      />
      {error ? (
        <Text className="font-mincho text-caption text-red-900" accessibilityLiveRegion="polite">
          ※ {error}
        </Text>
      ) : null}
    </View>
  );
}
