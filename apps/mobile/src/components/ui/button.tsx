import { useId, useState, type ReactNode } from 'react';
import {
  ActivityIndicator,
  Pressable,
  Text,
  View,
  type ImageSourcePropType,
  type LayoutChangeEvent,
} from 'react-native';
import Svg, { ClipPath, Defs, FeGaussianBlur, Filter, G, Image, Path } from 'react-native-svg';

import colors from '@/theme/colors';

/** バナーの高さ */
const HEIGHT = 78;
/** 右の先端の幅 */
const TIP = HEIGHT / 2;
/** 左の画像の幅 */
const PICTURE_WIDTH = 90;
/** 影 */
const SHADOW = { offsetY: 4, blur: 2 };
/** SVGを広げる余白 */
const PAD = SHADOW.offsetY + SHADOW.blur * 3;

type ButtonProps = {
  /** タイトル or 大きめ文字 */
  title: string;
  /** サブタイトル（上に表示） */
  subTitle?: string;
  /** 左の茶葉の写真。URIで渡す */
  leftImage?: ImageSourcePropType;
  /**
   * 左に矢印の形の枠を出す。leftImage がないとき（読み込み中・失敗したときも）は黒く塗る。
   * leftImage を渡したときは、これを付けなくても枠を出す
   */
  showPicture?: boolean;
  /** 右に出すアイコン */
  rightIcon?: ReactNode;
  /** 押すと下に中身を開くボタンのとき true */
  isAccordion?: boolean;
  /** アコーディオンが開いているとき true */
  isAccordionOpen?: boolean;
  onPress?: () => void;
  disabled?: boolean;
  /** Loading Indicatorを出してdisableにする */
  isLoading?: boolean;
  className?: string;
};

/**
 * 右向きの矢印の形をしたボタン
 */
export function Button({
  title,
  subTitle,
  leftImage,
  showPicture = false,
  rightIcon,
  isAccordion = false,
  isAccordionOpen = false,
  onPress,
  disabled = false,
  isLoading = false,
  className = '',
}: ButtonProps) {
  const inactive = disabled || isLoading;
  const hasPicture = showPicture || leftImage !== undefined;
  // 矢印のwidthは動的
  const [width, setWidth] = useState(0);
  const onLayout = (e: LayoutChangeEvent) => setWidth(e.nativeEvent.layout.width);

  return (
    <Pressable
      onPress={onPress}
      disabled={inactive}
      accessibilityRole="button"
      accessibilityLabel={subTitle ? `${subTitle} ${title}` : title}
      accessibilityState={{
        disabled: inactive,
        busy: isLoading,
        expanded: isAccordion ? isAccordionOpen : undefined,
      }}
      className={`${disabled ? 'opacity-40' : ''} ${className}`}
    >
      {({ pressed }) => (
        <View
          onLayout={onLayout}
          className={`flex-row items-center ${pressed ? 'opacity-70' : ''}`}
          style={{ height: HEIGHT, paddingRight: TIP }}
        >
          {width > 0 && <ArrowShape width={width} leftImage={leftImage} hasPicture={hasPicture} />}

          {hasPicture && <View style={{ width: PICTURE_WIDTH }} />}
          <View className={`flex-1 ${hasPicture ? 'pl-2' : 'pl-6'} ${isAccordion ? 'pe-6' : ''}`}>
            {subTitle && (
              <Text className="font-mincho text-subtitle text-ink" numberOfLines={1}>
                {subTitle}
              </Text>
            )}
            <Text
              className={`font-mincho text-button text-ink ${subTitle ? 'self-end' : ''}`}
              numberOfLines={1}
              adjustsFontSizeToFit
            >
              {title}
            </Text>
          </View>

          {isLoading ? (
            <ActivityIndicator className="ml-2" color={colors.ink} />
          ) : (
            rightIcon && <View className="ml-2">{rightIcon}</View>
          )}

          {isAccordion && isAccordionOpen && (
            <View
              className="absolute h-2.5 w-2.5 rounded-full bg-ink"
              style={{ top: HEIGHT / 2 - 5, right: TIP - 5 }}
            />
          )}
        </View>
      )}
    </Pressable>
  );
}

function ArrowShape({
  width,
  leftImage,
  hasPicture,
}: {
  width: number;
  leftImage?: ImageSourcePropType;
  hasPicture: boolean;
}) {
  const id = useId();
  const arrow = arrowPath(width);
  const picture = arrowPath(PICTURE_WIDTH);

  return (
    <Svg
      width={width + PAD * 2}
      height={HEIGHT + PAD * 2}
      style={{ position: 'absolute', left: -PAD, top: -PAD }}
      pointerEvents="none"
    >
      <Defs>
        <Filter id={`${id}-blur`} x="-10%" y="-30%" width="120%" height="160%">
          <FeGaussianBlur stdDeviation={SHADOW.blur} />
        </Filter>
        <ClipPath id={`${id}-picture`}>
          <Path d={picture} />
        </ClipPath>
        <ClipPath id={`${id}-shadow`}>
          <Path d={shadowAreaPath(width)} />
        </ClipPath>
      </Defs>
      <G transform={`translate(${PAD} ${PAD})`}>
        <G clipPath={`url(#${id}-shadow)`}>
          <Path
            d={arrowPath(width, SHADOW.offsetY)}
            fill={colors.shade}
            filter={`url(#${id}-blur)`}
          />
        </G>
        <Path d={arrow} fill={colors.paper} />
        {/* 枠は先に黒く塗り、写真があれば上に重ねる。写真がない・読み込めないときは黒のまま */}
        {hasPicture && <Path d={picture} fill={colors.ink} />}
        {leftImage && (
          <Image
            href={leftImage}
            width={PICTURE_WIDTH}
            height={HEIGHT}
            preserveAspectRatio="xMidYMid slice"
            clipPath={`url(#${id}-picture)`}
          />
        )}
      </G>
    </Svg>
  );
}

/** 幅 width・高さ HEIGHT で、右に 45° の先端がある矢印の形。dy だけ下にずらせる */
function arrowPath(width: number, dy = 0) {
  const body = width - TIP;
  return `M0 ${dy}H${body}L${width} ${HEIGHT / 2 + dy}L${body} ${HEIGHT + dy}H0Z`;
}

/** 影を出してよい範囲。上の辺から先端の上側の斜めを延ばした線より下 */
function shadowAreaPath(width: number) {
  const body = width - TIP;
  return `M${-PAD} 0H${body}L${width + PAD} ${HEIGHT / 2 + PAD}V${HEIGHT + PAD}H${-PAD}Z`;
}
