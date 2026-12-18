import type { ReactNode } from 'react';
import { Text, View } from 'react-native';

type CameraViewfinderProps = {
  /** カメラの映像（expo-camera の CameraView など）。渡さなければ「カメラ映像」の仮の表示を出す */
  children?: ReactNode;
  className?: string;
};

/** 四隅のガイドの、腕の長さと太さと、枠の端からの距離 */
const ARM = 27;
const THICK = 2;
const INSET = 19;

/**
 * カメラの映像と、その上に重ねる四隅の撮影ガイド（Figma のカメラ撮影画面）。
 * 映像は外から渡すので、カメラが使えない Storybook でも見た目を確かめられる
 */
export function CameraViewfinder({ children, className = '' }: CameraViewfinderProps) {
  return (
    <View className={`aspect-[345/302] overflow-hidden bg-viewfinder ${className}`}>
      {children ?? (
        <View className="flex-1 items-center justify-center">
          <Text className="font-mincho text-overlay text-guide">カメラ映像</Text>
        </View>
      )}
      <View pointerEvents="none" className="absolute inset-0">
        <Corner vertical="top" horizontal="left" />
        <Corner vertical="top" horizontal="right" />
        <Corner vertical="bottom" horizontal="left" />
        <Corner vertical="bottom" horizontal="right" />
      </View>
    </View>
  );
}

type CornerProps = { vertical: 'top' | 'bottom'; horizontal: 'left' | 'right' };

/** L 字の撮影ガイド1つ。横の棒と縦の棒を角に重ねる */
function Corner({ vertical, horizontal }: CornerProps) {
  const at = { [vertical]: INSET, [horizontal]: INSET };
  return (
    <>
      <View className="absolute bg-guide" style={{ ...at, width: ARM, height: THICK }} />
      <View className="absolute bg-guide" style={{ ...at, width: THICK, height: ARM }} />
    </>
  );
}
