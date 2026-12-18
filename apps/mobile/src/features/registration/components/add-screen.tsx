import { router } from 'expo-router';
import { ScrollView } from 'react-native';

import { ScreenHeader } from '@/components/ui/screen-header';
import { RegistrationMethodCard } from './registration-method-card';

export function AddScreen() {
  return (
    <ScrollView className="flex-1 bg-paper px-6 pt-6">
      <ScreenHeader title="新規追加" onBack={() => router.back()} />
      <RegistrationMethodCard
        number={1}
        title="カメラで登録"
        description="バーコードや包装を撮影"
        onPress={() => router.push('/stock/add/camera')}
      />
      <RegistrationMethodCard
        number={2}
        title="茶葉を探す"
        description="名前から茶葉を検索"
        onPress={() => router.push('/stock/add/search')}
      />
      <RegistrationMethodCard
        number={3}
        title="手入力する"
        description="茶葉の情報を入力"
        onPress={() => router.push('/stock/add/manual')}
      />
    </ScrollView>
  );
}
