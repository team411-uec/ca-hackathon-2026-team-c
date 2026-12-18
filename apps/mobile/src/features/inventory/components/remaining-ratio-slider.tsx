import { useEffect, useMemo, useRef, useState } from 'react';
import { PanResponder, Text, View } from 'react-native';

type RemainingRatioSliderProps = {
  /** 残りの割合（0〜100 の %） */
  value: number;
  onChange: (value: number) => void;
  /** 何 % 刻みで動かすか */
  step?: number;
  className?: string;
};

const THUMB = 21;

/**
 * リーフの残りの割合を、指でつまみを動かして目で見て入れるスライダー
 * （Figma の残量入力／リーフ「残りの割合」）。在庫の登録と在庫の編集の両方で使う
 */
export function RemainingRatioSlider({
  value,
  onChange,
  step = 5,
  className = '',
}: RemainingRatioSliderProps) {
  const [width, setWidth] = useState(0);
  // PanResponder は最初に1回だけ作るので、変わる値は ref から読む
  const latest = useRef({ width, step, onChange, startX: 0 });
  // 描画の途中で ref を書き換えないよう、描画のあとで最新の値を入れる
  useEffect(() => {
    latest.current = { ...latest.current, width, step, onChange };
  }, [width, step, onChange]);

  const panResponder = useMemo(() => {
    const update = (x: number) => {
      const { width: w, step: s, onChange: change } = latest.current;
      if (w <= 0) return;
      const ratio = Math.min(Math.max(x / w, 0), 1);
      change(Math.round((ratio * 100) / s) * s);
    };
    return PanResponder.create({
      onStartShouldSetPanResponder: () => true,
      onMoveShouldSetPanResponder: () => true,
      // 縦のスクロールの中に置いても、動かしている間はつまみを離さない
      onPanResponderTerminationRequest: () => false,
      onPanResponderGrant: (e) => {
        latest.current.startX = e.nativeEvent.locationX;
        update(latest.current.startX);
      },
      onPanResponderMove: (_, g) => update(latest.current.startX + g.dx),
    });
  }, []);

  const clamped = Math.min(Math.max(value, 0), 100);
  const filled = (width * clamped) / 100;
  const nudge = (delta: number) => onChange(Math.min(Math.max(clamped + delta, 0), 100));

  return (
    <View className={className}>
      <Text className="font-mincho text-option text-ink">残りの割合</Text>
      <Text className="text-center font-mincho-bold text-display text-ink">{clamped}%</Text>
      <View
        className="mx-2 h-[42px] justify-center"
        onLayout={(e) => setWidth(e.nativeEvent.layout.width)}
        accessible
        accessibilityRole="adjustable"
        accessibilityLabel="残りの割合"
        accessibilityValue={{ min: 0, max: 100, now: clamped, text: `${clamped}%` }}
        accessibilityActions={[{ name: 'increment' }, { name: 'decrement' }]}
        onAccessibilityAction={(e) =>
          nudge(e.nativeEvent.actionName === 'increment' ? step : -step)
        }
        {...panResponder.panHandlers}
      >
        {/* 位置はこの View を基準に取るので、中身は指を受けない */}
        <View pointerEvents="none" className="h-[3px] bg-track">
          <View className="h-full bg-ink" style={{ width: filled }} />
        </View>
        <View
          pointerEvents="none"
          className="absolute rounded-full bg-ink"
          style={{ width: THUMB, height: THUMB, left: filled - THUMB / 2 }}
        />
      </View>
      <View className="mx-2 flex-row justify-between">
        <Text className="font-mincho text-note text-muted">0%</Text>
        <Text className="font-mincho text-note text-muted">100%</Text>
      </View>
    </View>
  );
}
