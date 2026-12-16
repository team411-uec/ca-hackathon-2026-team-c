import { useLocalSearchParams } from 'expo-router';

import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

export function LotEditScreen() {
  const { lotId } = useLocalSearchParams<{ lotId: string }>();
  return <PlaceholderScreen title={`在庫の編集（${lotId}）`} />;
}
