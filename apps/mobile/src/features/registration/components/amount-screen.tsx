import { Link } from 'expo-router';
import { Text } from 'react-native';

import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

import { useRegistrationFlow } from '../hooks/use-registration-flow';

export function AmountScreen() {
  const { state } = useRegistrationFlow();
  return (
    <PlaceholderScreen title="個数・残りの割合の入力">
      {state.recognizedTeaName && (
        <Text className="font-mincho text-heading">{state.recognizedTeaName}</Text>
      )}
      <Link href="/stock" dismissTo>
        <Text className="text-base text-blue-600">登録する（ストックに戻る） →</Text>
      </Link>
    </PlaceholderScreen>
  );
}
