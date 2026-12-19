import { useEffect } from 'react';
import { Text, View } from 'react-native';
import Animated, {
  cancelAnimation,
  Easing,
  ReduceMotion,
  useAnimatedProps,
  useReducedMotion,
  useSharedValue,
  withTiming,
} from 'react-native-reanimated';
import Svg, { Circle } from 'react-native-svg';

import { UnderlineButton } from '@/components/ui/underline-button';
import colors from '@/theme/colors';

import { formatTimer, remainingRatio, spokenTimer } from '../logic/timer';

/** 円の直径と線の太さ（Figma の 時間・全周） */
const SIZE = 284;
const STROKE = 2;
/**
 * 残り時間の1文字ずつの枠の幅。明朝体の数字は文字ごとに幅が違い、
 * そのまま並べると1秒ごとにぐらつくので、数字とコロンを同じ幅の枠に入れて並べる
 */
const DIGIT_WIDTH = 50;
const COLON_WIDTH = 26;

const AnimatedCircle = Animated.createAnimatedComponent(Circle);

type TimerCardProps = {
  teaName: string;
  /** 残りの秒数。logic/timer.ts の remainingSeconds で出す */
  remaining: number;
  /** 全体の秒数 */
  total: number;
  /**
   * 動いている間の、終わる時刻（ミリ秒）。渡すと、リングを1秒ごとではなく滑らかに減らす。
   * 止めている・終わったときは渡さない
   */
  endsAt?: number | null;
  /** 止めているときの残り（ミリ秒）。渡すと、リングを止めた位置ちょうどに描く */
  remainingMs?: number | null;
  /** 円の下に出す状態（例: STEEPING、PAUSED、DONE） */
  status: string;
  /** 一時停止のボタンの文字。止めているときは「再開」にする */
  pauseLabel?: string;
  /** 一時停止・取り消しは、渡したものだけ出す（蒸らし完了ではどちらも渡さない） */
  onPause?: () => void;
  onCancel?: () => void;
};

/** 円の進捗と残り時間、一時停止・取り消し（Figma の蒸らしタイマー画面） */
export function TimerCard({
  teaName,
  remaining,
  total,
  endsAt = null,
  remainingMs = null,
  status,
  pauseLabel = '一時停止',
  onPause,
  onCancel,
}: TimerCardProps) {
  const radius = (SIZE - STROKE) / 2;
  const circumference = 2 * Math.PI * radius;
  // 終わったら円を全部塗る（Figma の蒸らし完了画面）
  const ratio =
    remaining <= 0
      ? 1
      : remainingRatio(remainingMs !== null ? remainingMs / 1000 : remaining, total);

  // 残りの割合。動いている間は、終わる時刻に向けて UI のスレッドで滑らかに 0 まで減らす
  const progress = useSharedValue(ratio);
  // 「動きを減らす」の設定のときは、これまでどおり1秒ごとに描き直す
  const reduceMotion = useReducedMotion();
  const animates = endsAt !== null && !reduceMotion;

  // 止めている・終わった・動きを減らすときは、そのときの割合の位置に描く
  useEffect(() => {
    if (animates) return;
    cancelAnimation(progress);
    progress.set(ratio);
  }, [animates, ratio, progress]);

  // 動いている間は、今の位置から終わる時刻まで一定の速さで減らす
  useEffect(() => {
    if (!animates || endsAt === null) return;
    const left = Math.max(0, endsAt - Date.now());
    progress.set(remainingRatio(left / 1000, total));
    // 時間の進みそのものを表すので、端末の設定で飛ばさない（動きを減らすときは上の effect で扱う）
    progress.set(
      withTiming(0, {
        duration: left,
        easing: Easing.linear,
        reduceMotion: ReduceMotion.Never,
      }),
    );
  }, [animates, endsAt, total, progress]);

  // 依存を明示する。ブラウザの Storybook（Vite）には Reanimated の Babel プラグインが入らず、渡さないと警告が出る
  const ringProps = useAnimatedProps(
    () => ({
      strokeDashoffset: circumference * (1 - progress.get()),
    }),
    [circumference, progress],
  );

  return (
    <View className="items-center gap-6">
      <View
        style={{ width: SIZE, height: SIZE }}
        className="items-center justify-center"
        // 数字を1文字ずつの Text に分けているので、まとめて1つの要素として読ませる
        accessible
        accessibilityRole="timer"
        accessibilityLabel={`${teaName} 残り${spokenTimer(remaining)}`}
      >
        <Svg width={SIZE} height={SIZE} style={{ position: 'absolute' }}>
          <Circle
            cx={SIZE / 2}
            cy={SIZE / 2}
            r={radius}
            stroke={colors.line}
            strokeWidth={STROKE}
            fill="none"
          />
          {/* 残りの分だけ、12時の位置から時計回りに線を引く */}
          <AnimatedCircle
            cx={SIZE / 2}
            cy={SIZE / 2}
            r={radius}
            stroke={colors.ink}
            strokeWidth={STROKE}
            fill="none"
            strokeDasharray={`${circumference} ${circumference}`}
            animatedProps={ringProps}
            transform={`rotate(-90 ${SIZE / 2} ${SIZE / 2})`}
          />
        </Svg>
        <Text className="font-mincho text-overlay text-ink" numberOfLines={1}>
          {teaName}
        </Text>
        <View className="flex-row">
          {[...formatTimer(remaining)].map((char, i) => (
            <Text
              key={i}
              className="text-center font-mincho-bold text-countdown text-ink"
              style={{ width: char === ':' ? COLON_WIDTH : DIGIT_WIDTH }}
              // 幅を決めた枠に入れているので、文字を大きくする設定で枠からはみ出さないようにする
              maxFontSizeMultiplier={1}
            >
              {char}
            </Text>
          ))}
        </View>
        <Text className="font-mincho text-caption tracking-[3px] text-ink">{status}</Text>
      </View>

      {(onPause || onCancel) && (
        // 2つのボタンを同じ幅の枠に入れ、「一時停止」が「再開」に変わっても位置がずれないようにする
        <View className="w-full flex-row items-center">
          {onPause && (
            <View className="flex-1">
              <UnderlineButton title={pauseLabel} onPress={onPause} className="self-center" />
            </View>
          )}
          {onPause && onCancel && <View className="h-9 w-px bg-line" />}
          {onCancel && (
            <View className="flex-1">
              <UnderlineButton title="取り消し" onPress={onCancel} className="self-center" />
            </View>
          )}
        </View>
      )}
    </View>
  );
}
