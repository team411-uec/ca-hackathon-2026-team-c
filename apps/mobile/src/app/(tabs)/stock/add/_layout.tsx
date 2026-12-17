import { Stack } from 'expo-router';

import { RegistrationFlowProvider } from '@/features/registration';

export default function AddLayout() {
  return (
    <RegistrationFlowProvider>
      <Stack>
        <Stack.Screen name="index" options={{ title: '新規追加' }} />
        <Stack.Screen name="candidates" options={{ title: '候補の選択' }} />
        <Stack.Screen name="draft" options={{ title: '下書きの確認' }} />
        <Stack.Screen name="amount" options={{ title: '個数・残りの割合' }} />
        <Stack.Screen name="search" options={{ title: '茶葉を探す' }} />
        <Stack.Screen name="manual" options={{ title: '手入力' }} />
      </Stack>
    </RegistrationFlowProvider>
  );
}
