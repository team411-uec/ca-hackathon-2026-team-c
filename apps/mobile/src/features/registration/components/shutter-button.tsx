import { Pressable, View } from 'react-native';

type ShutterButtonProps = {
  onPress: () => void;
  /** 撮影中・解析中など、押せないとき */
  disabled?: boolean;
  className?: string;
};

/** 写真を撮るボタン。細い外周の中に黒い丸（Figma のカメラ撮影画面「シャッター」） */
export function ShutterButton({ onPress, disabled = false, className = '' }: ShutterButtonProps) {
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      accessibilityRole="button"
      accessibilityLabel="撮影する"
      accessibilityState={{ disabled }}
      className={`h-[66px] w-[66px] items-center justify-center rounded-full border-[1.5px] border-ink active:opacity-60 ${disabled ? 'opacity-40' : ''} ${className}`}
    >
      <View className="h-[54px] w-[54px] rounded-full bg-ink" />
    </Pressable>
  );
}
