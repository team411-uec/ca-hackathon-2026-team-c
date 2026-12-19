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
    // Android でダイアログの外を押して閉じると空の画面に残るので、「戻る」でしか閉じられないようにする
    Alert.alert(
      '見つかりません',
      'この茶葉の情報は見つかりませんでした',
      [{ text: '戻る', onPress: () => router.back() }],
      { cancelable: false },
    );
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
          onPressRate={() => router.push({ pathname: '/teas/[teaId]/rate', params: { teaId } })}
          // 編集履歴は MVP 外（docs/spec.md）。仮の画面は、偽の API のときだけ開ける
          onPressHistory={
            process.env.EXPO_PUBLIC_API_MOCK === '1'
              ? () => router.push({ pathname: '/teas/[teaId]/history', params: { teaId } })
              : undefined
          }
          onPressBack={() => router.back()}
          // この茶葉のまま、個数・残りの割合の入力へ進む。茶葉は teaId で渡し、登録の流れの状態に入る
          onPressAddStock={() => router.push({ pathname: '/stock/add/amount', params: { teaId } })}
        />
      )}
    </ScrollView>
  );
}
