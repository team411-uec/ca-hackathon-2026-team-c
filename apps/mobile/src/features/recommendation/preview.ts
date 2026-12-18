import { useSyncExternalStore } from 'react';
import type { Conditions } from './components/mood-form';
import type { Suggestion } from './components/home-content';
import { MOODS, TEMPERATURES, MILKS } from './components/mood-choices';

/** #53 の契約確定まで、APIとは独立した表示確認用の例を使う。 */
export const examples: Suggestion[] = [
  {
    teaId: 'sample',
    name: 'アールグレイ',
    reason: 'ベルガモットの香りで気分転換。',
    drink: 'ホット・ストレート',
    brew: '熱湯で3分',
    inStock: true,
  },
  {
    name: 'ウバ',
    reason: 'すっきりした渋みを楽しめます。',
    drink: 'ミルクティー',
    brew: '熱湯で4分',
    inStock: false,
  },
];

export function previewSuggestions({ mood, temperature, milk }: Conditions): Suggestion[] {
  const moodLabel = MOODS.find((o) => o.key === mood)?.label;
  const drink = [...TEMPERATURES, ...MILKS]
    .filter((o) => o.key === temperature || o.key === milk)
    .map((o) => o.label)
    .join('・');
  return [
    {
      ...examples[0],
      teaId: 'sample-2',
      name: 'ダージリン',
      reason: `「${moodLabel}」を選んだ日の一杯に。`,
      drink,
    },
    { ...examples[1], drink },
  ];
}

const enabled = process.env.EXPO_PUBLIC_API_MOCK === '1';
const listeners = new Set<() => void>();
let current = { items: enabled ? examples : [], limited: false, unavailable: !enabled };
const snapshot = () => current;
function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
export function useToday() {
  return useSyncExternalStore(subscribe, snapshot, snapshot);
}
export function updatePreview(value: Conditions) {
  if (!enabled || current.limited) return;
  current = { items: previewSuggestions(value), limited: true, unavailable: false };
  listeners.forEach((listener) => listener());
}
