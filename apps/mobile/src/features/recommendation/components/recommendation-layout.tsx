import { useId, type ReactNode } from 'react';
import { ScrollView, View } from 'react-native';
import Svg, { Defs, ClipPath, Path, Image } from 'react-native-svg';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import colors from '@/theme/colors';

export function RecommendationLayout({ children }: { children: ReactNode }) {
  const clip = useId();
  // ホームインジケータやタブバーに、末尾のボタンと下の飾りが隠れないようにする
  const insets = useSafeAreaInsets();
  return (
    <View className="flex-1 bg-cream">
      <ScrollView
        showsVerticalScrollIndicator={false}
        contentContainerStyle={{ paddingBottom: 70 + insets.bottom }}
      >
        <View style={{ width: '100%', aspectRatio: 393 / 286 }} pointerEvents="none">
          <Svg width="100%" height="100%" viewBox="0 0 393 286">
            <Defs>
              <ClipPath id={clip}>
                <Path d="M0 0H393V286L0 217Z" />
              </ClipPath>
            </Defs>
            <Image
              href={require('@/assets/images/recommendation/hero.webp')}
              x={-29}
              y={-33}
              width={506}
              height={321}
              preserveAspectRatio="xMidYMid slice"
              clipPath={`url(#${clip})`}
            />
          </Svg>
        </View>
        <View className="-mt-3.5">{children}</View>
      </ScrollView>
      <View
        pointerEvents="none"
        className="absolute w-full h-[50px]"
        style={{ bottom: insets.bottom }}
      >
        <Svg width="100%" height="100%" viewBox="0 0 393 50" preserveAspectRatio="none">
          <Path d="M0 1L196 35L393 1V50H0Z" fill={colors.paper} />
          <Path d="M0 1L196 35L393 1" fill="none" stroke={colors.ink} />
        </Svg>
      </View>
    </View>
  );
}
