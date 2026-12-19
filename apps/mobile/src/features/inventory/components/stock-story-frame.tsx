import type { ReactNode } from 'react';
import { Image as ExpoImage } from 'expo-image';
import { Text, View } from 'react-native';
const nav = [
  { label: 'ホーム', image: require('@/assets/images/inventory/home.svg') },
  { label: 'ストック', image: require('@/assets/images/inventory/coffee.svg') },
  { label: '設定', image: require('@/assets/images/inventory/settings.svg') },
];

export function StockStoryFrame({ children }: { children: ReactNode }) {
  return (
    <View style={{ width: 393, height: 852 }} className="bg-cream overflow-hidden">
      {children}
      {/* 本番のタブは Expo Router が担当。ここでは Figma との比較だけに使う。 */}
      <View className="flex-row bg-paper items-center" style={{ height: 58 }}>
        {nav.map(({ label, image }) => (
          <View key={label} className="flex-1 items-center gap-0.5">
            <View
              className={`items-center justify-center rounded-2xl ${label === 'ストック' ? 'border border-ink' : ''}`}
              style={{ width: 56, height: 32 }}
            >
              <ExpoImage source={image} contentFit="contain" style={{ width: 25, height: 25 }} />
            </View>
            <Text className="text-ink text-[12px]">{label}</Text>
          </View>
        ))}
      </View>
    </View>
  );
}
