import { router } from 'expo-router';
import { Text, View } from 'react-native';

import { UnderlineButton } from '@/components/ui/underline-button';

import { StockList } from './stock-list';
import { useLots } from '../hooks/use-lots';
import { toStockItem } from '../lot-mapper';

export function StockScreen() {
  const lots = useLots();

  if (lots.isError) {
    return (
      <View className="flex-1 bg-cream px-6 pt-20 gap-6">
        <Text className="font-mincho text-body text-ink">在庫を取得できませんでした。</Text>
        <UnderlineButton
          title="再試行"
          onPress={() => {
            void lots.refetch();
          }}
        />
      </View>
    );
  }

  return (
    <StockList
      lots={(lots.data ?? []).map(toStockItem)}
      emptyMessage={lots.isPending ? '読み込み中…' : 'まだ紅茶がありません。'}
      onSearch={() => router.push('/stock/add/search')}
      onAdd={() => router.push('/stock/add')}
      onSelect={(lotId) => router.push({ pathname: '/stock/[lotId]', params: { lotId } })}
      onDetails={(teaId) => router.push({ pathname: '/teas/[teaId]', params: { teaId } })}
    />
  );
}
