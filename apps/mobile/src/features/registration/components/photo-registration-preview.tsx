import type { ReactNode } from 'react';
import { ScrollView, Text, View } from 'react-native';

import { ScreenHeader } from '@/components/ui/screen-header';
import { UnderlineButton } from '@/components/ui/underline-button';
import { CameraViewfinder } from './camera-viewfinder';
import { ShutterButton } from './shutter-button';

type Props = {
  children?: ReactNode;
  ready: boolean;
  busy?: boolean;
  error?: string;
  onBack: () => void;
  onCapture: () => void;
  onChoose: () => void;
  onManual: () => void;
};

export function PhotoRegistrationPreview({
  children,
  ready,
  busy,
  error,
  onBack,
  onCapture,
  onChoose,
  onManual,
}: Props) {
  return (
    <ScrollView className="flex-1 bg-cream px-6 pt-6">
      <ScreenHeader
        title="カメラで登録"
        description="バーコードや包装を撮影してください"
        onBack={onBack}
      />
      <CameraViewfinder className="mt-5">{children}</CameraViewfinder>
      <View className="mt-5 items-center justify-center">
        <ShutterButton disabled={!ready || busy} onPress={onCapture} />
        <View className="absolute left-0">
          <UnderlineButton title="写真を選ぶ" onPress={onChoose} />
        </View>
      </View>
      {busy && <Text accessibilityLiveRegion="polite">写真を読み取り中…</Text>}
      {!!error && <Text accessibilityRole="alert">{error}</Text>}
      <UnderlineButton title="手入力する" onPress={onManual} />
    </ScrollView>
  );
}
