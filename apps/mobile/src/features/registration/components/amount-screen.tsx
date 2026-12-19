import { Link } from 'expo-router';
import { Text } from 'react-native';

import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

import { useSelectedTeaId } from '../hooks/use-selected-tea-id';

export function AmountScreen() {
  // TODO: #32 で、この茶葉の名前を上部に出し、個数・残りの割合を入れて POST /v1/lots を呼ぶ
  const teaId = useSelectedTeaId();

  return (
    <PlaceholderScreen title="個数・残りの割合の入力">
      <Text className="text-neutral-500">選んだ茶葉: {teaId ?? '（まだ選んでいない）'}</Text>
      <Link href="/stock" dismissTo>
        <Text className="text-base text-blue-600">登録する（ストックに戻る） →</Text>
      </Link>
    </PlaceholderScreen>
  );
}
