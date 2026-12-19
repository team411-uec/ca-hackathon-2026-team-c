import { useState } from 'react';
import { View } from 'react-native';

import colors from '@/theme/colors';

import { MoodBubble } from './mood-bubble';

/** 泡1つ分の選択肢。x・y・size は Figma の幅 393 の画面での値（泡の左上） */
type BubbleOption<K extends string> = {
  key: K;
  label: string;
  color: string;
  darkText?: boolean;
  x: number;
  y: number;
  size: number;
};

/**
 * STEP1 気分。並びは Figma のまま、少しずらして散らす。
 * 淡い色の泡は白い文字だとコントラストが足りない（AA の 3:1 に届かない）ので、文字を黒にする
 */
export const MOODS = [
  {
    key: 'refreshing',
    label: 'すっきり',
    color: colors.bubble.refreshing,
    darkText: true,
    x: 29,
    y: 10,
    size: 110,
  },
  {
    key: 'relaxing',
    label: 'ほっと',
    color: colors.bubble.relaxing,
    darkText: true,
    x: 159,
    y: 0,
    size: 96,
  },
  {
    key: 'energizing',
    label: 'シャキッ',
    color: colors.bubble.energizing,
    darkText: true,
    x: 273,
    y: 28,
    size: 104,
  },
  {
    key: 'leisurely',
    label: 'のんびり',
    color: colors.bubble.leisurely,
    darkText: true,
    x: 21,
    y: 135,
    size: 112,
  },
  {
    key: 'elegant',
    label: '華やか',
    color: colors.bubble.elegant,
    darkText: true,
    x: 159,
    y: 114,
    size: 98,
  },
  {
    key: 'adventurous',
    label: '冒険',
    color: colors.bubble.adventurous,
    x: 271,
    y: 155,
    size: 92,
  },
] as const satisfies readonly BubbleOption<string>[];

/** STEP2 ホット/アイス */
export const TEMPERATURES = [
  { key: 'hot', label: 'ホット', color: colors.bubble.hot, x: 37, y: 0, size: 140 },
  { key: 'iced', label: 'アイス', color: colors.bubble.iced, x: 211, y: 40, size: 140 },
] as const satisfies readonly BubbleOption<string>[];

/** STEP3 ミルク */
export const MILKS = [
  {
    key: 'with_milk',
    label: 'ミルクあり',
    color: colors.bubble.withMilk,
    darkText: true,
    x: 37,
    y: 0,
    size: 140,
  },
  { key: 'no_milk', label: 'ミルクなし', color: colors.bubble.noMilk, x: 211, y: 40, size: 140 },
] as const satisfies readonly BubbleOption<string>[];

export type Mood = (typeof MOODS)[number]['key'];
export type Temperature = (typeof TEMPERATURES)[number]['key'];
export type Milk = (typeof MILKS)[number]['key'];

/** この直径以上の泡は文字を大きくする（Figma の幅 393 での値） */
const LARGE_BUBBLE = 140;

/** Figma の画面の幅。泡の位置と大きさは、実際の幅との比で伸び縮みさせる */
const FRAME_WIDTH = 393;

type MoodChoicesProps<K extends string> = {
  options: readonly BubbleOption<K>[];
  onSelect: (key: K) => void;
  disabled?: boolean;
  className?: string;
};

/**
 * 泡を散らして並べた選択肢（Figma のリコメンド画面の気分・ホット/アイス・ミルク）。
 * 画面の左右の余白を含めた幅いっぱいに置く（画面の余白は負のマージンで打ち消す）
 */
export function MoodChoices<K extends string>({
  options,
  onSelect,
  disabled = false,
  className = '',
}: MoodChoicesProps<K>) {
  const [width, setWidth] = useState(0);
  const scale = width / FRAME_WIDTH;
  const height = Math.max(...options.map((o) => o.y + o.size));

  return (
    <View
      className={className}
      style={{ height: height * (scale || 1) }}
      onLayout={(e) => setWidth(e.nativeEvent.layout.width)}
    >
      {width > 0 &&
        options.map((o) => (
          <View key={o.key} className="absolute" style={{ left: o.x * scale, top: o.y * scale }}>
            <MoodBubble
              label={o.label}
              size={o.size * scale}
              color={o.color}
              darkText={'darkText' in o && o.darkText}
              large={o.size >= LARGE_BUBBLE}
              onPress={() => onSelect(o.key)}
              disabled={disabled}
            />
          </View>
        ))}
    </View>
  );
}
