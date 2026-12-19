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
  /** 写真の読み取りを使えないとき true。シャッターと「写真を選ぶ」を押せなくする */
  unavailable?: boolean;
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
  unavailable,
  error,
  onBack,
  onCapture,
  onChoose,
  onManual,
}: Props) {
  return (
    <ScrollView
      className="flex-1 bg-cream"
      // 見出しを自分で出す画面なので、ステータスバーの分は OS に空けてもらう。下は、浮かぶタブバーに隠れないよう広く取る
      contentInsetAdjustmentBehavior="automatic"
      contentContainerClassName="px-6 pt-6 pb-32"
    >
      <ScreenHeader
        title="カメラで登録"
        description="バーコードや包装を撮影してください"
        onBack={onBack}
      />
      <CameraViewfinder className="mt-5">{children}</CameraViewfinder>
      <View className="mt-5 items-center justify-center">
        <ShutterButton disabled={unavailable || !ready || busy} onPress={onCapture} />
        <View className="absolute left-0">
          <UnderlineButton title="写真を選ぶ" onPress={onChoose} disabled={unavailable || busy} />
        </View>
      </View>
      {busy && (
        <Text accessibilityLiveRegion="polite" className="mt-4 font-mincho text-body text-ink">
          写真を読み取り中…
        </Text>
      )}
      {!!error && (
        <Text accessibilityRole="alert" className="mt-4 font-mincho text-body text-rust">
          {error}
        </Text>
      )}
      <UnderlineButton title="手入力する" onPress={onManual} className="mt-6" />
    </ScrollView>
  );
}
