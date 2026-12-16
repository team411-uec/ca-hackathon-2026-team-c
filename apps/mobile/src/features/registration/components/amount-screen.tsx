import { Link } from 'expo-router';
import { Text } from 'react-native';

import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

export function AmountScreen() {
  return (
    <PlaceholderScreen title="個数・残りの割合の入力">
      <Link href="/stock" dismissTo>
        <Text className="text-base text-blue-600">登録する（ストックに戻る） →</Text>
      </Link>
    </PlaceholderScreen>
  );
}
