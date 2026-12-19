import { useId, useState, type ReactNode } from 'react';
import {
  ActivityIndicator,
  Pressable,
  Text,
  useWindowDimensions,
  View,
  type ImageSourcePropType,
  type LayoutChangeEvent,
} from 'react-native';
import Svg, {
  Circle,
  ClipPath,
  Defs,
  FeGaussianBlur,
  Filter,
  G,
  Image,
  Line,
  Path,
  Rect,
} from 'react-native-svg';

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
/** 劣化注意のスタンプ。値は Figma の「劣化注意試作｜印章の微調整」から */
const STAMP = {
  /** 円の中心（バナーの左上から） */
  cx: 141.6,
  cy: 54.7,
  /** 傾き（度） */
  rotate: -5,
  /** ギザギザの外側・内側の半径と、山の数 */
  outer: 54,
  inner: 50.5,
  teeth: 32,
  /** 内側の細い円の半径 */
  ring: 45,
  /** 上下の細い罫線の、中心からの距離と長さ */
  ruleY: 15.3,
  ruleWidth: 50.4,
  /** 文字の枠 */
  labelWidth: 104.4,
  labelHeight: 28.8,
  /** 文字の大きさ。スタンプの円に合わせた Figma の値をそのまま使う */
  fontSize: 18.9,
};
/** スタンプの文字の右端。タイトルがここより左に来ないようにする（18.9px × 4文字の半分を中心から足す） */
const STAMP_TEXT_RIGHT = STAMP.cx + 38;
/** スタンプの上半分を薄く隠して、サブタイトルを読みやすくする帯（Figma の Rectangle 14） */
const STAMP_VEIL = { x: 78, y: -2, width: 154, height: 39, opacity: 0.94 };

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
  /** 劣化注意のスタンプを押す（開封日と保存容器から、劣化しやすいと判断したとき） */
  isStale?: boolean;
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
  isStale = false,
  className = '',
}: ButtonProps) {
  const inactive = disabled || isLoading;
  const hasPicture = showPicture || leftImage !== undefined;
  // タイトルの列の左端（写真の枠の幅 + pl-2、写真がなければ pl-6）
  const titleLeft = hasPicture ? PICTURE_WIDTH + 8 : 24;
  // 矢印のwidthは動的
  const [width, setWidth] = useState(0);
  const onLayout = (e: LayoutChangeEvent) => setWidth(e.nativeEvent.layout.width);
  const { width: windowWidth } = useWindowDimensions();

  return (
    <Pressable
      onPress={onPress}
      disabled={inactive}
      accessibilityRole="button"
      accessibilityLabel={[subTitle, title, isStale ? '劣化注意' : undefined]
        .filter(Boolean)
        .join(' ')}
      accessibilityState={{
        disabled: inactive,
        busy: isLoading,
        expanded: isAccordion ? isAccordionOpen : undefined,
      }}
      className={`flex ${disabled ? 'opacity-40' : ''} ${className}`}
    >
      {({ pressed }) => (
        <View
          onLayout={onLayout}
          className={`flex-row items-center ${pressed ? 'opacity-70' : ''}`}
          style={{ height: HEIGHT, paddingRight: TIP }}
        >
          {width > 0 && (
            <ArrowShape
              width={width}
              leftImage={leftImage}
              hasPicture={hasPicture}
              isStale={isStale}
            />
          )}
          {isStale && <StampLabel />}

          {hasPicture && <View style={{ width: PICTURE_WIDTH }} />}
          <View className={`flex-1 ${hasPicture ? 'pl-2' : 'pl-6'} ${isAccordion ? 'pe-6' : ''}`}>
            {subTitle && (
              <Text className="font-mincho text-subtitle text-ink" numberOfLines={1}>
                {subTitle}
              </Text>
            )}
            <Text
              className={`font-mincho text-button text-ink ${subTitle ? 'self-end' : ''}`}
              // スタンプの文字と重ならないよう、タイトルをスタンプより右に収める
              style={
                isStale
                  ? {
                      marginLeft: STAMP_TEXT_RIGHT - titleLeft,
                      alignSelf: 'stretch',
                      textAlign: 'right',
                    }
                  : undefined
              }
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
            <>
              <View
                className="absolute h-2.5 w-2.5 rounded-full bg-ink"
                style={{ top: HEIGHT / 2 - 5, right: TIP - 5 }}
              />
              {/* ティーバッグの糸。先端から画面の右端まで線を伸ばす（はみ出した分は画面で切れる） */}
              {width > 0 && (
                <View
                  pointerEvents="none"
                  className="absolute h-px bg-ink"
                  style={{ top: HEIGHT / 2, left: width, width: windowWidth }}
                />
              )}
            </>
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
  isStale,
}: {
  width: number;
  leftImage?: ImageSourcePropType;
  hasPicture: boolean;
  isStale: boolean;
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
        <ClipPath id={`${id}-arrow`}>
          <Path d={arrow} />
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
        {/* スタンプは矢印の中だけに見せる。影は付けない。写真より先に描いて、写真の下に敷く */}
        {isStale && (
          <G clipPath={`url(#${id}-arrow)`}>
            <StampRing />
            <Rect {...STAMP_VEIL} fill={colors.paper} />
          </G>
        )}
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

/** 劣化注意のスタンプの、ギザギザの縁・細い円・罫線。文字は StampLabel で重ねる */
function StampRing() {
  const { ruleY, ruleWidth } = STAMP;
  return (
    <G transform={`translate(${STAMP.cx} ${STAMP.cy}) rotate(${STAMP.rotate})`}>
      <Path d={zigzagPath()} fill={colors.paper} stroke={colors.rust} strokeWidth={1.5} />
      <Circle r={STAMP.ring} fill="none" stroke={colors.rust} strokeWidth={0.9} />
      {[-ruleY, ruleY].map((y) => (
        <Line
          key={y}
          x1={-ruleWidth / 2}
          x2={ruleWidth / 2}
          y1={y}
          y2={y}
          stroke={colors.rust}
          strokeOpacity={0.3}
          strokeWidth={0.9}
        />
      ))}
    </G>
  );
}

/**
 * スタンプの「劣化注意」の文字。SVG の Text は端末によって明朝が効かないことがあるので、
 * 普通の Text を同じ位置・傾きで重ねる。文字は矢印の内側に収まるので、切り抜きはいらない
 */
function StampLabel() {
  const { cx, cy, labelWidth, labelHeight } = STAMP;
  return (
    <View
      pointerEvents="none"
      className="absolute items-center justify-center"
      style={{
        left: cx - labelWidth / 2,
        top: cy - labelHeight / 2,
        width: labelWidth,
        height: labelHeight,
        transform: [{ rotate: `${STAMP.rotate}deg` }],
      }}
    >
      <Text className="font-mincho-bold text-rust" style={{ fontSize: STAMP.fontSize }}>
        劣化注意
      </Text>
    </View>
  );
}

/** 中心を原点にした、山が teeth 個あるギザギザの円 */
function zigzagPath() {
  const { outer, inner, teeth } = STAMP;
  const points = Array.from({ length: teeth * 2 }, (_, i) => {
    const r = i % 2 === 0 ? outer : inner;
    const a = (Math.PI * i) / teeth - Math.PI / 2;
    return `${(r * Math.cos(a)).toFixed(2)} ${(r * Math.sin(a)).toFixed(2)}`;
  });
  return `M${points.join('L')}Z`;
}
