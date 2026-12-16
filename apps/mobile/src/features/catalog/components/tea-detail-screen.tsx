import { useLocalSearchParams } from 'expo-router';

import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

export function TeaDetailScreen() {
  const { teaId } = useLocalSearchParams<{ teaId: string }>();
  return (
    <PlaceholderScreen
      title={`茶葉の詳細（${teaId}）`}
      links={[
        { label: '情報を直す', href: { pathname: '/teas/[teaId]/edit', params: { teaId } } },
        { label: '履歴を見る', href: { pathname: '/teas/[teaId]/history', params: { teaId } } },
      ]}
    />
  );
}
