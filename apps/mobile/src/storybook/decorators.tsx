import type { Decorator } from '@storybook/react-native';
import { View } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import {
  useFonts,
  ZenOldMincho_400Regular,
  ZenOldMincho_700Bold,
} from '@expo-google-fonts/zen-old-mincho';
import type { ReactNode } from 'react';

function Fonts({ children }: { children: ReactNode }) {
  const [loaded, error] = useFonts({ ZenOldMincho_400Regular, ZenOldMincho_700Bold });
  if (!loaded && !error) return null; // 読み込み中は何も出さない
  return children;
}

/** 端末とブラウザの両方の Storybook で、すべての story に付ける装飾 */
export const decorators: Decorator[] = [
  (Story) => (
    // アプリでは Expo Router が SafeAreaProvider を付けるが、Storybook にはないので、ここで付ける
    <SafeAreaProvider>
      <Fonts>
        <View className="flex-1 bg-cream p-4">
          <Story />
        </View>
      </Fonts>
    </SafeAreaProvider>
  ),
];
