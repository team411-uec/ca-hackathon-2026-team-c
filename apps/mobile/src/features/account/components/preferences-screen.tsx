import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Alert, ScrollView, Text } from 'react-native';

import { UnderlineButton } from '@/components/ui/underline-button';

import { canSavePreferences, EMPTY_PREFERENCES } from '../logic/preferences';
import { PreferencesForm } from './preferences-form';

/**
 * 好みの変更（docs/screens.md の設定 → 好みの変更）。
 * TODO: 仮の画面。PUT /v1/me/preferences が openapi.json に入ったら保存をつなぎ、GET で好みを取れるようになったら初期値に入れる
 * （いまは未選択から始め、保存しても送らずに戻る）
 */
export function PreferencesScreen() {
  const router = useRouter();
  const [draft, setDraft] = useState(EMPTY_PREFERENCES);

  const save = () =>
    Alert.alert('（仮）保存しました', '好みはまだサーバーに送っていません', [
      { text: 'OK', onPress: () => router.back() },
    ]);

  return (
    <ScrollView
      className="flex-1 bg-cream"
      contentContainerClassName="gap-6 px-6 py-6"
      contentInsetAdjustmentBehavior="automatic"
    >
      <Text className="font-mincho text-body text-muted">
        好きな香りと味の好みは、おすすめに使います
      </Text>
      <PreferencesForm value={draft} onChange={setDraft} />
      <UnderlineButton
        className="self-center"
        title="保存する"
        onPress={save}
        disabled={!canSavePreferences(draft)}
      />
    </ScrollView>
  );
}
