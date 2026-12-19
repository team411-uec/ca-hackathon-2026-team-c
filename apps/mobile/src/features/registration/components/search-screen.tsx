import { useRouter } from 'expo-router';
import { useState } from 'react';
import { ScrollView, Text } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { $api } from '@/api/client';
import { QueryState } from '@/components/ui/query-state';
import { ScreenHeader } from '@/components/ui/screen-header';
import { UnderlineButton } from '@/components/ui/underline-button';

import { TeaSearchBar } from './tea-search-bar';
import { TeaSearchResults } from './tea-search-results';

/** 茶葉を探す（Figma の茶葉検索画面）。名前・メーカーで探し、見つからなければ手入力へ */
export function SearchScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const [text, setText] = useState('');
  // 「検索」を押したときの言葉。入力のたびには探さない
  const [query, setQuery] = useState('');
  const searched = query !== '';
  const result = $api.useQuery(
    'get',
    '/v1/teas',
    { params: { query: { q: query } } },
    { enabled: searched },
  );

  return (
    <ScrollView
      className="flex-1 bg-cream"
      contentContainerClassName="px-6"
      contentContainerStyle={{ paddingTop: insets.top + 24, paddingBottom: 48 }}
      keyboardShouldPersistTaps="handled"
    >
      <ScreenHeader title="茶葉を探す" onBack={() => router.back()} />
      <TeaSearchBar
        className="mt-4"
        value={text}
        onChangeText={setText}
        onSubmit={() => setQuery(text.trim())}
      />

      {searched && result.error && (
        <QueryState isLoading={false} error={result.error} onRetry={() => result.refetch()} />
      )}
      {searched && !result.error && (
        <TeaSearchResults
          className="mt-6"
          results={result.data ?? []}
          isLoading={result.isLoading}
          onPressDetail={(teaId) => router.push({ pathname: '/teas/[teaId]', params: { teaId } })}
        />
      )}

      <Text className="mt-8 font-mincho text-body text-muted">探している茶葉がないときは</Text>
      <UnderlineButton
        className="mt-2"
        title="手入力で登録する ›"
        onPress={() => router.push('/stock/add/manual')}
      />
    </ScrollView>
  );
}
