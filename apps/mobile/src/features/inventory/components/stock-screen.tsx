import { router } from 'expo-router';

import { StockList } from './stock-list';
import { adjustPreviewLot, usePreviewLots } from '../preview-data';

/** API 接続前のプレビュー。認証・API クライアントには手を加えない。 */
export function StockScreen() {
  const lots = usePreviewLots();
  return (
    <StockList
      lots={lots}
      emptyMessage="在庫APIは未接続です。"
      onAdjust={adjustPreviewLot}
      onSearch={() => router.push('/stock/add/search')}
      onAdd={() => router.push('/stock/add')}
      onSelect={(lotId) => router.push({ pathname: '/stock/[lotId]', params: { lotId } })}
      onDetails={(teaId) => router.push({ pathname: '/teas/[teaId]', params: { teaId } })}
      onBrew={(lotId, seconds, cups) =>
        router.push({
          pathname: '/stock/timer',
          params: { lotId, seconds: String(seconds), cups: String(cups) },
        })
      }
    />
  );
}
