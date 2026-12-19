import { router } from 'expo-router';
import { Alert } from 'react-native';

import { toApiErrorKind } from '@/api/errors';
import { QueryState } from '@/components/ui/query-state';

import { useLots, useStartBrew } from '../hooks/use-stock';
import { toStockItem } from '../lot-mapper';
import { StockList } from './stock-list';

export function StockScreen() {
  const lots = useLots();
  const brew = useStartBrew();

  return (
    <StockList
      lots={(lots.data ?? []).map(toStockItem)}
      // 読み込み中・失敗は、一覧の空のときの文の代わりに出す
      emptyMessage={lots.data ? 'まだ紅茶がありません。' : ''}
      isBrewing={brew.isPending}
      onBrew={(teaId, cups, steepSeconds) =>
        brew.start({ teaId, cups, steepSeconds }, (error) =>
          toApiErrorKind(error) === 'conflict'
            ? // 409 は在庫が足りないときと、1杯分の量が分からないときの2つ（docs/frontend.md）
              Alert.alert(
                '淹れられませんでした',
                '在庫が足りないか、1杯分の量が決まっていません。在庫の編集で確かめてください',
              )
            : Alert.alert('淹れられませんでした', '通信できるところで、もう一度試してください'),
        )
      }
      onSearch={() => router.push('/stock/add/search')}
      onAdd={() => router.push('/stock/add')}
      onSelect={(lotId) => router.push({ pathname: '/stock/[lotId]', params: { lotId } })}
      onDetails={(teaId) => router.push({ pathname: '/teas/[teaId]', params: { teaId } })}
      status={
        <QueryState
          isLoading={lots.isLoading}
          error={lots.error}
          onRetry={() => void lots.refetch()}
        />
      }
    />
  );
}
