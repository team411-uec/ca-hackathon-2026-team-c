import { Text, View } from 'react-native';

import type { PreferencesDraft } from '../logic/preferences';
import { AromaSelector, type AromaKey } from './aroma-selector';
import { PreferenceScale } from './preference-scale';

type PreferencesFormProps = {
  value: PreferencesDraft;
  onChange: (value: PreferencesDraft) => void;
  className?: string;
};

const TASTES = [
  { field: 'body', label: 'コク', minLabel: '軽やか', maxLabel: '濃厚' },
  { field: 'astringency', label: '渋み', minLabel: '穏やか', maxLabel: '強い' },
  { field: 'sweetness', label: '甘み', minLabel: '控えめ', maxLabel: '豊か' },
] as const;

/**
 * 好みの入力欄（Figma の設定画面「好みの設定」）。好みの登録（onboarding）と設定の好みの変更の両方で使う。
 * 保存は持たず、入力値を value / onChange で受け渡す
 */
export function PreferencesForm({ value, onChange, className = '' }: PreferencesFormProps) {
  return (
    <View className={`gap-6 ${className}`}>
      <View className="gap-3">
        <Text className="font-mincho text-subtitle text-ink" accessibilityRole="header">
          香り
        </Text>
        <AromaSelector
          value={value.aromas as AromaKey[]}
          onChange={(aromas) => onChange({ ...value, aromas })}
        />
      </View>

      {TASTES.map(({ field, label, minLabel, maxLabel }) => (
        <PreferenceScale
          key={field}
          label={label}
          minLabel={minLabel}
          maxLabel={maxLabel}
          value={value[field] ?? undefined}
          onChange={(level) => onChange({ ...value, [field]: level })}
        />
      ))}
    </View>
  );
}
