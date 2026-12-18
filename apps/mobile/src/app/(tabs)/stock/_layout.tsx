import { Stack } from 'expo-router';

export default function StockLayout() {
  return (
    <Stack>
      <Stack.Screen name="index" options={{ title: 'ストック', headerShown: false }} />
      <Stack.Screen name="[lotId]" options={{ title: '在庫の編集' }} />
      <Stack.Screen name="add" options={{ headerShown: false }} />
    </Stack>
  );
}
