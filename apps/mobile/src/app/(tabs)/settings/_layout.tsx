import { Stack } from 'expo-router';

export default function SettingsLayout() {
  return (
    <Stack>
      <Stack.Screen name="index" options={{ title: '設定' }} />
      <Stack.Screen name="preferences" options={{ title: '好みの変更' }} />
      <Stack.Screen name="email" options={{ title: 'メールアドレスの登録' }} />
    </Stack>
  );
}
