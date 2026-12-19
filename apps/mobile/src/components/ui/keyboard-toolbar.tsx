import { ChevronDown, ChevronUp } from 'lucide-react-native';
import { InputAccessoryView, Platform, Pressable, Text, View } from 'react-native';

import colors from '@/theme/colors';

type KeyboardToolbarProps = {
  /** 入力欄の inputAccessoryViewID に同じ値を渡す */
  nativeID: string;
  /** 渡さない（先頭の欄）ときは押せなくする */
  onPrevious?: () => void;
  /** 渡さない（最後の欄）ときは押せなくする */
  onNext?: () => void;
  onDone: () => void;
};

/**
 * キーボードの上に出す「前の欄・次の欄・完了」の帯（iOS の Safari のフォームと同じ）。
 * iOS にしかない仕組みなので、Android では何も出さない。Android はキーボードの「次へ」キーで進む
 */
export function KeyboardToolbar({ nativeID, onPrevious, onNext, onDone }: KeyboardToolbarProps) {
  if (Platform.OS !== 'ios') return null;

  return (
    <InputAccessoryView nativeID={nativeID}>
      <View className="flex-row items-center justify-between border-t border-divider bg-cream px-4 py-2">
        <View className="flex-row gap-6">
          <ToolbarButton label="前の欄" icon={ChevronUp} onPress={onPrevious} />
          <ToolbarButton label="次の欄" icon={ChevronDown} onPress={onNext} />
        </View>
        <ToolbarButton label="キーボードを閉じる" text="完了" onPress={onDone} />
      </View>
    </InputAccessoryView>
  );
}

function ToolbarButton({
  label,
  text,
  icon: Icon,
  onPress,
}: {
  label: string;
  /** 文字のボタン（アイコンがないとき） */
  text?: string;
  icon?: typeof ChevronUp;
  onPress?: () => void;
}) {
  const disabled = !onPress;
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      hitSlop={8}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled }}
      className={`px-1 py-1 active:opacity-60 ${disabled ? 'opacity-30' : ''}`}
    >
      {Icon ? (
        <Icon size={24} color={colors.ink} strokeWidth={1.75} />
      ) : (
        <Text className="font-mincho text-subtitle text-ink">{text}</Text>
      )}
    </Pressable>
  );
}
