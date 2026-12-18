import type { Meta, StoryObj } from '@storybook/react-native';
import { View } from 'react-native';
import { fn } from 'storybook/test';

import { ScreenHeader } from '@/components/ui/screen-header';
import { UnderlineButton } from '@/components/ui/underline-button';

import { CameraViewfinder } from './camera-viewfinder';
import { ShutterButton } from './shutter-button';

const meta = {
  component: CameraViewfinder,
} satisfies Meta<typeof CameraViewfinder>;

export default meta;

type Story = StoryObj<typeof meta>;

/** カメラの映像の代わりに仮の表示を出す */
export const Placeholder: Story = {};

/** カメラ撮影画面と同じく、見出し・映像・写真を選ぶ・シャッターを並べる */
export const CameraScreenLayout: Story = {
  render: () => (
    <View>
      <ScreenHeader
        title="カメラで登録"
        description="バーコードや包装を撮影してください"
        onBack={fn()}
      />
      <CameraViewfinder className="mt-5" />
      {/* シャッターは画面の中央に置き、写真を選ぶは左に重ねる（Figma と同じ） */}
      <View className="mt-5 items-center justify-center">
        <ShutterButton onPress={fn()} />
        <View className="absolute left-0">
          <UnderlineButton title="写真を選ぶ" onPress={fn()} />
        </View>
      </View>
    </View>
  ),
};
