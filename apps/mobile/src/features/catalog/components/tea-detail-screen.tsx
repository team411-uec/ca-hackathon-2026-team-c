import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect } from 'react';
import { Alert, ScrollView } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { toApiErrorKind } from '@/api/errors';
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
  // 404（消えた茶葉）と 422（id の形が違う）は、何度試しても開けないので、知らせて前の画面に戻る
  const kind = tea.error ? toApiErrorKind(tea.error) : undefined;
  const notFound = kind === 'not_found' || kind === 'invalid';

  useEffect(() => {
    if (!notFound) return;
    Alert.alert('見つかりません', 'この茶葉の情報は見つかりませんでした', [
      { text: '戻る', onPress: () => router.back() },
    ]);
  }, [notFound, router]);

  return (
    <ScrollView
      className="flex-1 bg-cream"
      contentContainerClassName="px-6"
      contentContainerStyle={{ paddingTop: insets.top + 24, paddingBottom: 48 }}
    >
      <ScreenHeader title="茶葉の情報" className="mb-3" />
      <QueryState
        isLoading={tea.isLoading}
        error={notFound ? null : tea.error}
        onRetry={() => tea.refetch()}
      />
      {tea.data && (
        <TeaDetail
          tea={tea.data}
          onPressEdit={() => router.push({ pathname: '/teas/[teaId]/edit', params: { teaId } })}
          onPressBack={() => router.back()}
          // TODO: docs/screens.md の流れは、この茶葉のまま「個数・残りの割合の入力」へ進む。
          // 登録の流れ（registration）に茶葉を渡す口ができるまでは、新規追加の入口へ移る
          onPressAddStock={() => router.push('/stock/add')}
        />
      )}
    </ScrollView>
  );
}
