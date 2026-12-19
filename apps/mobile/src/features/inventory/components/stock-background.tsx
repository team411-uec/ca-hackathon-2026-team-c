import { useId } from 'react';
import { View } from 'react-native';
import Svg, { ClipPath, Defs, G, Image, Path } from 'react-native-svg';
import colors from '@/theme/colors';
const background = require('@/assets/images/inventory/stock-background.webp');
/** Figma 290:117 の背景。写真は画面全体ではなく、斜めのマスク内だけに置く。 */
export function StockPhoto() {
  const id = useId();
  return (
    <View pointerEvents="none" className="absolute inset-0">
      <Svg width="100%" height="100%" viewBox="0 0 393 794" preserveAspectRatio="none">
        <Defs>
          <ClipPath id={id}>
            <Path d="M369.5 -24 L748.7 114 L438.1 967 L58.9 829.3 Z" />
          </ClipPath>
        </Defs>

        <G clipPath={`url(#${id})`} opacity={0.25}>
          <Image
            href={background}
            x={-234}
            y={-21}
            width={1325}
            height={884}
            preserveAspectRatio="xMidYMid slice"
          />
        </G>
      </Svg>
    </View>
  );
}

/** 一覧ではスクロール領域の手前、編集画面では従来どおり背景に置く。 */
export function StockFrame() {
  return (
    <View pointerEvents="none" className="absolute inset-0">
      <Svg width="100%" height="100%" viewBox="0 0 393 794" preserveAspectRatio="none">
        <Path d="M0 0 H393 V50 L199 16 L0 51 Z" fill={colors.paper} />
        <Path d="M0 51 L199 16 L393 50" fill="none" stroke={colors.ink} strokeWidth={1} />
        <Path d="M0 745 L196 779 L393 745 V794 H0 Z" fill={colors.paper} />
        <Path d="M0 745 L196 779 L393 745" fill="none" stroke={colors.ink} strokeWidth={1} />
      </Svg>
    </View>
  );
}
