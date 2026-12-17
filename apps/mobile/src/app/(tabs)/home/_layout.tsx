import { Stack } from 'expo-router';

export default function HomeLayout() {
  return (
    <Stack>
      <Stack.Screen name="index" options={{ title: 'ホーム' }} />
      <Stack.Screen name="mood" options={{ title: '気分を選ぶ' }} />
    </Stack>
  );
}
