import { router } from 'expo-router';
import { ScrollView } from 'react-native';

import { ScreenHeader } from '@/components/ui/screen-header';

import { useRegistrationFlow } from '../hooks/use-registration-flow';
import { RegistrationMethodCard } from './registration-method-card';

type Method = '/stock/add/camera' | '/stock/add/search' | '/stock/add/manual';

export function AddScreen() {
  const { reset } = useRegistrationFlow();
  // 前の登録の途中の値（茶葉・写真）を残さないよう、どの方法でも始める前に空にする
  const start = (href: Method) => {
    reset();
    router.push(href);
  };
  return (
    <ScrollView
      className="flex-1 bg-cream"
      // 見出しを自分で出す画面なので、ステータスバーの分は OS に空けてもらう。下は、浮かぶタブバーに隠れないよう広く取る
      contentInsetAdjustmentBehavior="automatic"
      contentContainerClassName="px-6 pt-6 pb-32"
    >
      <ScreenHeader title="新規追加" onBack={() => router.back()} />
      <RegistrationMethodCard
        number={1}
        title="カメラで登録"
        description="バーコードや包装を撮影"
        onPress={() => start('/stock/add/camera')}
      />
      <RegistrationMethodCard
        number={2}
        title="茶葉を探す"
        description="名前から茶葉を検索"
        onPress={() => start('/stock/add/search')}
      />
      <RegistrationMethodCard
        number={3}
        title="手入力する"
        description="茶葉の情報を入力"
        onPress={() => start('/stock/add/manual')}
      />
    </ScrollView>
  );
}
