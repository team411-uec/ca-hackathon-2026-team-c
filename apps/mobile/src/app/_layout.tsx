import '../global.css';
import {
  useFonts,
  ZenOldMincho_400Regular,
  ZenOldMincho_700Bold,
} from '@expo-google-fonts/zen-old-mincho';

import { QueryClientProvider } from '@tanstack/react-query';
import { Stack } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { useEffect } from 'react';

import { queryClient } from '@/api/client';
import { AuthErrorScreen, AuthProvider, useAuth } from '@/features/account';

SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <RootNavigator />
      </AuthProvider>
    </QueryClientProvider>
  );
}

/** ログイン状態で見せる画面を切り替える（docs/frontend.md の「ログイン状態による振り分け」） */
function RootNavigator() {
  const { status, error, retry } = useAuth();
  const [fontsLoaded, fontsError] = useFonts({
    ZenOldMincho_400Regular,
    ZenOldMincho_700Bold,
  });

  const fontsReady = fontsLoaded || fontsError !== null;
  const showsSplash = !fontsReady || (status === 'loading' && !error);

  useEffect(() => {
    if (!showsSplash) SplashScreen.hide();
  }, [showsSplash]);

  if (!fontsReady) return null;

  if (status === 'loading') {
    return error ? <AuthErrorScreen onRetry={retry} /> : null;
  }

  return (
    <Stack>
      <Stack.Protected guard={status === 'ready'}>
        <Stack.Screen name="index" options={{ headerShown: false }} />
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen
          name="teas/[teaId]/index"
          options={{ title: '茶葉の詳細', headerShown: false }}
        />
        {/* 見出しと「戻る」は、画面の中の ScreenHeader が出す */}
        <Stack.Screen
          name="teas/[teaId]/edit"
          options={{ title: '茶葉情報の編集', headerShown: false }}
        />
        <Stack.Screen
          name="teas/[teaId]/history"
          options={{ title: '編集履歴', headerShown: false }}
        />
        <Stack.Screen name="teas/[teaId]/rate" options={{ title: '星評価', headerShown: false }} />
        {/* 蒸らし中にタブで閉じないよう、タブの外に全画面で出す（docs/frontend.md） */}
        <Stack.Screen
          name="timer"
          options={{
            title: '抽出タイマー',
            headerShown: false,
            presentation: 'fullScreenModal',
            gestureEnabled: false,
          }}
        />
      </Stack.Protected>
      <Stack.Protected guard={status === 'needsPreferences'}>
        <Stack.Screen name="onboarding" options={{ headerShown: false }} />
      </Stack.Protected>
      <Stack.Screen name="login" options={{ title: 'ログイン', presentation: 'modal' }} />
    </Stack>
  );
}
