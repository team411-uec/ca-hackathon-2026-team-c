import { Stack } from 'expo-router';

export default function StockLayout() {
  return (
    <Stack>
      {/* 一覧と編集は、見出しを自分で出すので Stack の見出しを消す */}
      <Stack.Screen name="index" options={{ title: 'ストック', headerShown: false }} />
      <Stack.Screen name="[lotId]" options={{ title: '在庫の編集', headerShown: false }} />
      <Stack.Screen name="add" options={{ headerShown: false }} />
    </Stack>
  );
}
