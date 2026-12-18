import { useLocalSearchParams, useRouter } from 'expo-router';
import { ScrollView } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { QueryState } from '@/components/ui/query-state';
import { ScreenHeader } from '@/components/ui/screen-header';

import { useTea } from '../hooks/use-tea';
import { TeaDetail } from './tea-detail';

/** 茶葉の詳細（docs/screens.md）。フレーバー・産地・特徴、在庫、星評価 */
export function TeaDetailScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { teaId = '' } = useLocalSearchParams<{ teaId: string }>();
  const tea = useTea(teaId);

  return (
    <ScrollView
      className="flex-1 bg-cream"
      contentContainerClassName="px-6"
      contentContainerStyle={{ paddingTop: insets.top + 24, paddingBottom: 48 }}
    >
      <ScreenHeader title="茶葉の情報" className="mb-3" />
      <QueryState isLoading={tea.isLoading} error={tea.error} onRetry={() => tea.refetch()} />
      {tea.data && (
        <TeaDetail
          tea={tea.data}
          onPressEdit={() => router.push({ pathname: '/teas/[teaId]/edit', params: { teaId } })}
          onPressBack={() => router.back()}
          onPressAddStock={() => router.push('/stock/add')}
        />
      )}
    </ScrollView>
  );
}
