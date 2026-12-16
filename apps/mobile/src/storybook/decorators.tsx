import type { Decorator } from '@storybook/react-native';
import { View } from 'react-native';

/** 端末とブラウザの両方の Storybook で、すべての story に付ける装飾 */
export const decorators: Decorator[] = [
  (Story) => (
    <View className="flex-1 bg-white p-4">
      <Story />
    </View>
  ),
];
