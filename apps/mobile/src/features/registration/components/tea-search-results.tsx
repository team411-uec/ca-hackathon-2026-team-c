import { ActivityIndicator, Pressable, Text, View } from 'react-native';

import colors from '@/theme/colors';

export type TeaSearchResult = {
  id: string;
  name: string;
  maker?: string | null;
};

type TeaSearchResultsProps = {
  results: TeaSearchResult[];
  /** 「詳しく見る」を押したとき。茶葉の詳細から在庫に追加する */
  onPressDetail: (id: string) => void;
  /** 検索している間 */
  isLoading?: boolean;
  className?: string;
};

/** 検索結果の見出し・件数と、茶葉の一覧（Figma の茶葉検索画面「検索結果」） */
export function TeaSearchResults({
  results,
  onPressDetail,
  isLoading = false,
  className = '',
}: TeaSearchResultsProps) {
  return (
    <View className={className}>
      <View className="flex-row items-baseline justify-between">
        <Text className="font-mincho-bold text-subtitle text-ink" accessibilityRole="header">
          検索結果
        </Text>
        {!isLoading && (
          <Text className="font-mincho text-note text-muted">{results.length} 件</Text>
        )}
      </View>

      {isLoading ? (
        <ActivityIndicator className="mt-6" color={colors.ink} accessibilityLabel="検索中" />
      ) : results.length === 0 ? (
        <Text className="mt-4 font-mincho text-body text-muted">
          見つかりませんでした。名前やメーカーを変えて探してください
        </Text>
      ) : (
        <View className="mt-2">
          {results.map((tea) => (
            <ResultRow key={tea.id} tea={tea} onPressDetail={() => onPressDetail(tea.id)} />
          ))}
        </View>
      )}
    </View>
  );
}

function ResultRow({ tea, onPressDetail }: { tea: TeaSearchResult; onPressDetail: () => void }) {
  return (
    <Pressable
      onPress={onPressDetail}
      accessibilityRole="button"
      accessibilityLabel={[tea.name, tea.maker].filter(Boolean).join(' ')}
      accessibilityHint="詳しく見る"
      className="border-b border-divider py-3 active:opacity-60"
    >
      <Text className="font-mincho text-lead text-ink" numberOfLines={1}>
        {tea.name}
      </Text>
      <View className="mt-1 flex-row items-end justify-between gap-3">
        <Text className="flex-1 font-mincho text-body text-muted" numberOfLines={1}>
          {tea.maker ?? ''}
        </Text>
        <Text className="font-mincho text-body text-ink">詳しく見る ›</Text>
      </View>
    </Pressable>
  );
}
