import { Text, View } from 'react-native';
import Svg, { Circle } from 'react-native-svg';

import { UnderlineButton } from '@/components/ui/underline-button';
import colors from '@/theme/colors';

import { formatTimer, remainingRatio } from '../logic/timer';

/** 円の直径と線の太さ（Figma の 時間・全周） */
const SIZE = 284;
const STROKE = 2;

type TimerCardProps = {
  teaName: string;
  /** 残りの秒数。logic/timer.ts の remainingSeconds で出す */
  remaining: number;
  /** 全体の秒数 */
  total: number;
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
  status,
  pauseLabel = '一時停止',
  onPause,
  onCancel,
}: TimerCardProps) {
  const radius = (SIZE - STROKE) / 2;
  const circumference = 2 * Math.PI * radius;
  // 終わったら円を全部塗る（Figma の蒸らし完了画面）
  const ratio = remaining <= 0 ? 1 : remainingRatio(remaining, total);

  return (
    <View className="items-center gap-6">
      <View
        style={{ width: SIZE, height: SIZE }}
        className="items-center justify-center"
        accessibilityRole="timer"
        accessibilityLabel={`${teaName} 残り${formatTimer(remaining)}`}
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
          <Circle
            cx={SIZE / 2}
            cy={SIZE / 2}
            r={radius}
            stroke={colors.ink}
            strokeWidth={STROKE}
            fill="none"
            strokeDasharray={`${circumference} ${circumference}`}
            strokeDashoffset={circumference * (1 - ratio)}
            transform={`rotate(-90 ${SIZE / 2} ${SIZE / 2})`}
          />
        </Svg>
        <Text className="font-mincho text-overlay text-ink" numberOfLines={1}>
          {teaName}
        </Text>
        <Text className="font-mincho-bold text-countdown text-ink">{formatTimer(remaining)}</Text>
        <Text className="font-mincho text-caption tracking-[3px] text-ink">{status}</Text>
      </View>

      {(onPause || onCancel) && (
        <View className="flex-row items-center gap-8">
          {onPause && <UnderlineButton title={pauseLabel} onPress={onPause} />}
          {onPause && onCancel && <View className="h-9 w-px bg-line" />}
          {onCancel && <UnderlineButton title="取り消し" onPress={onCancel} />}
        </View>
      )}
    </View>
  );
}
