import { Timer } from 'lucide-react-native';
import { Pressable, Text, View } from 'react-native';

import { CountStepper } from '@/components/ui/count-stepper';
import { UnderlineButton } from '@/components/ui/underline-button';
import colors from '@/theme/colors';

import { formatTimer } from '../logic/timer';

type BrewSettingsCardProps = {
  /** 蒸らし時間（秒）。初期値は茶葉の推奨、自分で直した値があればそれ */
  steepSeconds: number;
  /** 時間を押したとき（時間を選ぶ画面やシートを開く）。渡さなければ押せない */
  onPressSteepTime?: () => void;
  /** 残り杯数 */
  cups: number;
  onChangeCups: (cups: number) => void;
  /** 「紅茶を入れる」を押したとき */
  onBrew: () => void;
  /** 淹れた記録を送っている間 */
  isBrewing?: boolean;
  className?: string;
};

/**
 * ストックで茶葉のカードを開いたときの中身。蒸らし時間・紅茶を入れる・残り杯数
 */
export function BrewSettingsCard({
  steepSeconds,
  onPressSteepTime,
  cups,
  onChangeCups,
  onBrew,
  isBrewing = false,
  className = '',
}: BrewSettingsCardProps) {
  const time = formatTimer(steepSeconds);

  return (
    <View className={className}>
      <Text className="font-mincho text-subtitle text-ink">蒸らし時間設定</Text>

      <Pressable
        onPress={onPressSteepTime}
        disabled={!onPressSteepTime}
        accessibilityRole={onPressSteepTime ? 'button' : 'text'}
        accessibilityLabel={`蒸らし時間 ${time}`}
        accessibilityHint={onPressSteepTime ? '蒸らし時間を変える' : undefined}
        className="flex-row items-center active:opacity-60"
      >
        <Timer size={64} color={colors.ink} strokeWidth={0.75} />
        <Text
          className="flex-1 text-center font-mincho text-[96px] leading-[124px] text-ink"
          numberOfLines={1}
          adjustsFontSizeToFit
        >
          {time}
        </Text>
      </Pressable>

      {/* 下線は画面の右端まで伸ばす */}
      <UnderlineButton
        title="紅茶を入れる"
        size="large"
        onPress={onBrew}
        isLoading={isBrewing}
        className="-mr-6 ml-28"
      />

      <View className="mt-7 flex-row items-center gap-3">
        <Text className="font-mincho text-subtitle text-ink">残り杯数</Text>
        <CountStepper value={cups} onChange={onChangeCups} label="残り杯数" />
      </View>
    </View>
  );
}
