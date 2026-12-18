import { Alert, Pressable, Text } from 'react-native';

import { toApiErrorKind } from '@/api/errors';
import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

import { useStartBrew } from '../hooks/use-stock';

// TODO: 在庫一覧は #115（#37）で作る。それまでの仮の画面。
// 一覧の「紅茶を入れる」からは useStartBrew の start({ teaId, cups, steepSeconds }) を呼ぶ
// 仮の画面の茶葉は偽の API（src/mocks/teas.ts）にしかない。本物の API では id が uuid でないので 422 になるため、偽の API のときだけ出す
const mock = process.env.EXPO_PUBLIC_API_MOCK === '1';

export function StockScreen() {
  const brew = useStartBrew();

  return (
    <PlaceholderScreen
      title="ストック"
      links={[
        { label: '新規で追加', href: '/stock/add' },
        { label: '在庫の編集（仮）', href: '/stock/sample' },
        ...(mock ? [{ label: '詳しく見る（仮）', href: '/teas/tea-earl-grey' } as const] : []),
      ]}
    >
      {mock && (
        <Pressable
          accessibilityRole="button"
          disabled={brew.isPending}
          onPress={() =>
            brew.start({ teaId: 'tea-earl-grey', cups: 1 }, (error) =>
              toApiErrorKind(error) === 'conflict'
                ? // 409 は在庫が足りないときと、1杯分の量が分からないときの2つ（docs/frontend.md）
                  Alert.alert(
                    '淹れられませんでした',
                    '在庫が足りないか、1杯分の量が決まっていません。在庫の編集で確かめてください',
                  )
                : Alert.alert('淹れられませんでした', '通信できるところで、もう一度試してください'),
            )
          }
        >
          <Text className="text-base text-blue-600">
            {brew.isPending ? '記録しています…' : '紅茶を入れる（仮） →'}
          </Text>
        </Pressable>
      )}
    </PlaceholderScreen>
  );
}
