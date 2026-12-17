import { Minus, Plus } from 'lucide-react-native';
import { useState, type ReactNode } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';

import colors from '@/theme/colors';

type CountStepperProps = {
  value: number;
  onChange: (value: number) => void;
  min?: number;
  max?: number;
  /** 単位（杯とか） */
  unit?: string;
  /** 読み上げで、何の数かを伝える（例: 杯数） */
  label: string;
  /** true のとき数を枠で囲む */
  boxed?: boolean;
  className?: string;
};

/** 杯数増減ボタン */
export function CountStepper({
  value,
  onChange,
  min = 0,
  max = 99,
  unit = '杯',
  label,
  boxed = false,
  className = '',
}: CountStepperProps) {
  const canDecrease = value > min;
  const canIncrease = value < max;

  return (
    <View
      className={`flex-row items-center gap-3 ${className}`}
      accessibilityRole="adjustable"
      accessibilityLabel={label}
      accessibilityValue={{ min, max, now: value, text: `${value}${unit}` }}
      accessibilityActions={[{ name: 'increment' }, { name: 'decrement' }]}
      onAccessibilityAction={(e) => {
        if (e.nativeEvent.actionName === 'increment' && canIncrease) onChange(value + 1);
        if (e.nativeEvent.actionName === 'decrement' && canDecrease) onChange(value - 1);
      }}
    >
      <RoundButton
        label={`${label}を減らす`}
        disabled={!canDecrease}
        onPress={() => onChange(value - 1)}
      >
        <Minus size={20} color={colors.ink} />
      </RoundButton>
      <View className="flex-row items-baseline gap-1">
        {boxed ? (
          <NumberBox value={value} min={min} max={max} label={label} onChange={onChange} />
        ) : (
          <Text className="font-mincho text-subtitle text-ink">{value}</Text>
        )}
        <Text className="font-mincho text-subtitle text-ink">{unit}</Text>
      </View>
      <RoundButton
        label={`${label}を増やす`}
        disabled={!canIncrease}
        onPress={() => onChange(value + 1)}
      >
        <Plus size={20} color={colors.ink} />
      </RoundButton>
    </View>
  );
}

/** 数を直接入力する枠 */
function NumberBox({
  value,
  min,
  max,
  label,
  onChange,
}: {
  value: number;
  min: number;
  max: number;
  label: string;
  onChange: (value: number) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState('');

  const commit = () => {
    setEditing(false);
    const n = Number.parseInt(text, 10);
    // 空のまま確定したときは、元の数に戻す
    if (Number.isNaN(n)) return;
    // (under min || over max)の時はmin/maxに丸める
    onChange(Math.min(max, Math.max(min, n)));
  };

  return (
    <TextInput
      value={editing ? text : String(value)}
      onFocus={() => {
        setText(String(value));
        setEditing(true);
      }}
      onChangeText={(next) => setText(next.replace(/[^0-9]/g, ''))} // 数値以外を許容しない
      onBlur={commit}
      onSubmitEditing={commit}
      keyboardType="number-pad"
      returnKeyType="done"
      maxLength={String(max).length}
      selectTextOnFocus
      accessibilityLabel={label}
      className="min-w-10 border border-ink px-2 py-0 text-center font-mincho text-subtitle text-ink"
    />
  );
}

function RoundButton({
  label,
  disabled,
  onPress,
  children,
}: {
  label: string;
  disabled: boolean;
  onPress: () => void;
  children: ReactNode;
}) {
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled }}
      hitSlop={8}
      className={`h-10 w-10 items-center justify-center rounded-full border border-line bg-paper active:opacity-60 ${disabled ? 'opacity-30' : ''}`}
    >
      {children}
    </Pressable>
  );
}
