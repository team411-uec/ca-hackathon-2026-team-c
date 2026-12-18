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
  /** 何杯分淹れるか（初期値は1杯。docs/spec.md の「淹れた記録」） */
  cups: number;
  /** 淹れられる上限（残り杯数・個数）。小数は切り捨てる。0 でも1杯は選べるが、在庫が足りなければバックエンドが弾く */
  maxCups?: number;
  onChangeCups: (cups: number) => void;
  /** 「紅茶を入れる」を押したとき */
  onBrew: () => void;
  /** 淹れた記録を送っている間 */
  isBrewing?: boolean;
  className?: string;
};

/**
 * ストックで茶葉のカードを開いたときの中身。蒸らし時間・紅茶を入れる・淹れる杯数。
 * Figma では「残り杯数」だが、仕様（docs/spec.md の「淹れた記録」）に合わせて淹れる杯数（初期値1杯）を選ぶ形にしている
 */
export function BrewSettingsCard({
  steepSeconds,
  onPressSteepTime,
  cups,
  maxCups = 99,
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
          className="flex-1 text-center font-mincho text-clock text-ink"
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
        <Text className="font-mincho text-subtitle text-ink">杯数</Text>
        <CountStepper
          value={cups}
          onChange={onChangeCups}
          min={1}
          max={Math.max(1, Math.floor(maxCups))}
          label="淹れる杯数"
        />
      </View>
    </View>
  );
}
