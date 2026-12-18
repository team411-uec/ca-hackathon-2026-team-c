import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Alert, ScrollView } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { QueryState } from '@/components/ui/query-state';

import { useBrew, useLots, type LotSummary } from '../hooks/use-stock';
import { StockList } from './stock-list';

/** ストック（docs/screens.md）。カードを開くと蒸らし時間・杯数・紅茶を入れる */
export function StockScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const lots = useLots();
  const brew = useBrew();
  const [openLotId, setOpenLotId] = useState<string | null>(null);
  const [cups, setCups] = useState(1);

  const toggle = (lotId: string) => {
    setOpenLotId((current) => (current === lotId ? null : lotId));
    // 別のカードを開いたら、杯数は初期値の1杯に戻す
    setCups(1);
  };

  const startBrew = (lot: LotSummary) => {
    brew.mutate(
      { teaId: lot.teaId, cups },
      {
        onSuccess: (result) => {
          setOpenLotId(null);
          setCups(1);
          router.push({
            pathname: '/timer',
            params: {
              brewId: result.brewId,
              teaName: result.teaName,
              steepSeconds: String(result.steepSeconds),
              teaSummary: result.teaSummary,
              tip: result.tip,
            },
          });
        },
        onError: () =>
          Alert.alert('記録できませんでした', '通信できるところで、もう一度試してください'),
      },
    );
  };

  return (
    <ScrollView
      className="flex-1 bg-cream"
      contentContainerStyle={{ paddingTop: insets.top + 24, paddingBottom: 48 }}
    >
      <QueryState isLoading={lots.isLoading} error={lots.error} onRetry={() => lots.refetch()} />
      {lots.data && (
        <StockList
          lots={lots.data}
          openLotId={openLotId}
          onToggle={toggle}
          cups={cups}
          onChangeCups={setCups}
          onBrew={startBrew}
          isBrewing={brew.isPending}
          onPressDetail={(lot) =>
            router.push({ pathname: '/teas/[teaId]', params: { teaId: lot.teaId } })
          }
          onPressSearch={() => router.push('/stock/add/search')}
          onPressAdd={() => router.push('/stock/add')}
        />
      )}
    </ScrollView>
  );
}
