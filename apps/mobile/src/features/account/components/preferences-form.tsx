import { Text } from 'react-native';

/** 好みの入力欄。好みの登録（onboarding）と設定の好みの変更の両方で使う */
export function PreferencesForm() {
  // TODO: 飲み方・味の好み（3段階×3）・フレーバー系統・カフェインを入れ、PUT /v1/me/preferences で保存する
  return <Text className="text-neutral-500">好みの入力欄</Text>;
}
