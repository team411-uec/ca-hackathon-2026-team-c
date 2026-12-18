import { Alert, Pressable, Text } from 'react-native';

import { toApiErrorKind } from '@/api/errors';
import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

import { useStartBrew } from '../hooks/use-stock';

// TODO: 在庫一覧は #115（#37）で作る。それまでの仮の画面。
// 一覧の「紅茶を入れる」からは useStartBrew の start({ teaId, cups, steepSeconds }) を呼ぶ
export function StockScreen() {
  const brew = useStartBrew();

  return (
    <PlaceholderScreen
      title="ストック"
      links={[
        { label: '新規で追加', href: '/stock/add' },
        { label: '在庫の編集（仮）', href: '/stock/sample' },
        { label: '詳しく見る（仮）', href: '/teas/tea-earl-grey' },
      ]}
    >
      {/* 偽の API（EXPO_PUBLIC_API_MOCK=1）なら、この茶葉で淹れられる */}
      <Pressable
        accessibilityRole="button"
        disabled={brew.isPending}
        onPress={() =>
          brew.start({ teaId: 'tea-earl-grey', cups: 1 }, (error) =>
            toApiErrorKind(error) === 'conflict'
              ? Alert.alert('在庫が足りません', '在庫を追加するか、杯数を減らしてください')
              : Alert.alert('淹れられませんでした', '通信できるところで、もう一度試してください'),
          )
        }
      >
        <Text className="text-base text-blue-600">
          {brew.isPending ? '記録しています…' : '紅茶を入れる（仮） →'}
        </Text>
      </Pressable>
    </PlaceholderScreen>
  );
}
