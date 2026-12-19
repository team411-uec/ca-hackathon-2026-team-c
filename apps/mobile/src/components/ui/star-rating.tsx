import { Star } from 'lucide-react-native';
import { Pressable, View } from 'react-native';

import colors from '@/theme/colors';

type StarRatingProps = {
  /** 0 から max までの評価 */
  value: number;
  /** 渡さないときは表示だけになる */
  onChange?: (value: number) => void;
  max?: number;
  /** 星 1 つの大きさ（px） */
  size?: number;
  /** 読み上げで、何の評価かを伝える */
  label?: string;
  className?: string;
};

/** ★★★★☆ の評価 */
export function StarRating({
  value,
  onChange,
  max = 5,
  size = 32,
  label = '評価',
  className = '',
}: StarRatingProps) {
  const stars = Array.from({ length: max }, (_, i) => i + 1);
  const editable = onChange !== undefined;
  const text = `${max}段階中${value}`;

  if (!editable) {
    return (
      <View
        className={`flex-row ${className}`}
        accessible
        accessibilityRole="image"
        accessibilityLabel={`${label} ${text}`}
      >
        {stars.map((n) => (
          <StarIcon key={n} filled={n <= value} size={size} />
        ))}
      </View>
    );
  }

  return (
    <View
      className={`flex-row ${className}`}
      accessible
      accessibilityRole="adjustable"
      accessibilityLabel={label}
      accessibilityValue={{ min: 0, max, now: value, text }}
      accessibilityActions={[{ name: 'increment' }, { name: 'decrement' }]}
      onAccessibilityAction={(e) => {
        if (e.nativeEvent.actionName === 'increment' && value < max) onChange(value + 1);
        if (e.nativeEvent.actionName === 'decrement' && value > 0) onChange(value - 1);
      }}
    >
      {stars.map((n) => (
        <Pressable key={n} onPress={() => onChange(n)} hitSlop={4} className="active:opacity-60">
          <StarIcon filled={n <= value} size={size} />
        </Pressable>
      ))}
    </View>
  );
}

function StarIcon({ filled, size }: { filled: boolean; size: number }) {
  return (
    <Star
      size={size}
      color={colors.ink}
      fill={filled ? colors.ink : 'transparent'}
      strokeWidth={1.5}
    />
  );
}
