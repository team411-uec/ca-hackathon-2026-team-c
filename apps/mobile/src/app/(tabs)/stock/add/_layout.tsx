import { Stack } from 'expo-router';

import { RegistrationFlowProvider } from '@/features/registration';

export default function AddLayout() {
  return (
    <RegistrationFlowProvider>
      <Stack>
        {/* ScreenHeader を自分で出す画面は、Stack の見出しを消す（二重になるため） */}
        <Stack.Screen name="index" options={{ headerShown: false }} />
        <Stack.Screen name="camera" options={{ headerShown: false }} />
        <Stack.Screen name="candidates" options={{ title: '候補の選択' }} />
        <Stack.Screen name="draft" options={{ title: '下書きの確認' }} />
        <Stack.Screen name="amount" options={{ title: '個数・残りの割合' }} />
        <Stack.Screen name="search" options={{ title: '茶葉を探す' }} />
        <Stack.Screen name="manual" options={{ title: '手入力' }} />
      </Stack>
    </RegistrationFlowProvider>
  );
}
