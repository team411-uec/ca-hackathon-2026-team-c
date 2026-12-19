import { CameraView, scanFromURLAsync, useCameraPermissions } from 'expo-camera';
import { launchImageLibraryAsync } from 'expo-image-picker';
import { router, useFocusEffect } from 'expo-router';
import { useCallback, useRef, useState } from 'react';
import { AccessibilityInfo, Pressable, Text, View } from 'react-native';

import { analyzeAvailable, useAnalyzePhoto } from '../hooks/use-analyze-photo';
import { useRegistrationFlow } from '../hooks/use-registration-flow';
import { PhotoRegistrationPreview } from './photo-registration-preview';

/** カメラの映像の代わりに、濃い背景の上へ出す案内文 */
const guideText = 'px-6 text-center font-mincho text-overlay text-guide';

export function CameraScreen() {
  const camera = useRef<CameraView>(null);
  const jan = useRef<{ value: string; time: number } | undefined>(undefined);
  const active = useRef(false);
  const lock = useRef(false);
  const [focused, setFocused] = useState(false);
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [permission, requestPermission] = useCameraPermissions();
  const { update, reset } = useRegistrationFlow();
  const analyze = useAnalyzePhoto();

  useFocusEffect(
    useCallback(() => {
      active.current = true;
      setFocused(true);
      return () => {
        active.current = false;
        setFocused(false);
        setReady(false);
        jan.current = undefined;
      };
    }, []),
  );

  async function readPhoto(library: boolean) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setError('');
    AccessibilityInfo.announceForAccessibility('写真を読み取っています');
    try {
      // 撮る直前に見えていた JAN。写真そのものから読めなかったときの代わりにする
      const seen =
        !library && jan.current && Date.now() - jan.current.time < 1800
          ? jan.current.value
          : undefined;
      let uri: string | undefined;
      if (library) {
        const result = await launchImageLibraryAsync({ mediaTypes: ['images'] });
        if (result.canceled) return;
        uri = result.assets[0]?.uri;
      } else {
        uri = (await camera.current?.takePictureAsync())?.uri;
      }
      if (!uri) throw new Error();
      if (!active.current) return;
      // 構え直しても取りこぼさないよう、撮った写真・選んだ写真そのものからも JAN を探す
      const [found] = await scanFromURLAsync(uri, ['ean13', 'ean8']).catch(() => []);
      const code = found?.data ?? seen;
      const { href, ...selection } = await analyze.mutateAsync({ photoUri: uri, janCode: code });
      if (!active.current) return;
      // 前の登録の途中の値を残さないよう、空にしてから入れる
      reset();
      update({ photoUri: uri, janCode: code, ...selection });
      router.push(href);
    } catch {
      if (active.current) setError('写真を取得できませんでした。もう一度お試しください。');
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }

  return (
    <PhotoRegistrationPreview
      ready={ready}
      busy={busy}
      unavailable={!analyzeAvailable}
      error={analyzeAvailable ? error : '写真の読み取りは、まだ使えません。手入力してください。'}
      onBack={() => router.back()}
      onCapture={() => void readPhoto(false)}
      onChoose={() => void readPhoto(true)}
      onManual={() => router.push('/stock/add/manual')}
    >
      {!analyzeAvailable ? (
        <View className="flex-1 items-center justify-center">
          <Text className={guideText}>いまは使えません</Text>
        </View>
      ) : permission?.granted && focused ? (
        <CameraView
          ref={camera}
          style={{ flex: 1 }}
          onCameraReady={() => setReady(true)}
          onMountError={() =>
            setError('カメラを起動できませんでした。写真を選ぶか手入力してください。')
          }
          barcodeScannerSettings={{ barcodeTypes: ['ean13', 'ean8'] }}
          onBarcodeScanned={({ data }) => {
            jan.current = { value: data, time: Date.now() };
          }}
        />
      ) : (
        // 濃い背景の上なので、黒い文字の UnderlineButton は使えない。案内文と同じ明るい色にする
        <View className="flex-1 items-center justify-center">
          {permission?.canAskAgain ? (
            <Pressable
              onPress={() => void requestPermission()}
              accessibilityRole="button"
              className="min-h-11 justify-center border-b border-guide px-2 active:opacity-60"
            >
              <Text className="font-mincho text-overlay text-guide">カメラの使用を許可</Text>
            </Pressable>
          ) : (
            <Text className={guideText}>
              {permission ? '設定からカメラの使用を許可してください' : 'カメラを確認中'}
            </Text>
          )}
        </View>
      )}
    </PhotoRegistrationPreview>
  );
}
