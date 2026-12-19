import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Alert, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { ScreenHeader } from '@/components/ui/screen-header';
import { UnderlineButton } from '@/components/ui/underline-button';

type Edit = { id: string; who: string; at: string; field: string; before: string; after: string };

// 仮のデータ。GET /teas/{tea_id}/edits がマージされたら置き換える
const MOCK_EDITS: Edit[] = [
  {
    id: 'e3',
    who: 'ゲスト（あなた）',
    at: '2026-12-18 21:04',
    field: '産地',
    before: 'インド',
    after: 'インド・ダージリン',
  },
  {
    id: 'e2',
    who: '紅茶好きさん',
    at: '2026-12-15 09:30',
    field: 'フレーバー',
    before: '（空欄）',
    after: 'マスカット',
  },
  {
    id: 'e1',
    who: '紅茶好きさん',
    at: '2026-12-10 18:12',
    field: 'メーカー',
    before: '（空欄）',
    after: 'ルピシア',
  },
];

/**
 * 編集履歴（docs/screens.md）。共有の茶葉情報を、誰がいつ何に変えたか。一番新しい1件だけ、1つ前に戻せる。
 * MVP 外の画面（docs/spec.md）。TODO(#43): 仮の画面。いまは戻しても、この画面の中だけで消える
 */
export function TeaHistoryScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const [edits, setEdits] = useState(MOCK_EDITS);

  const revert = (edit: Edit) => {
    Alert.alert('1つ前に戻しますか？', `${edit.field}を「${edit.before}」に戻します`, [
      { text: 'やめる', style: 'cancel' },
      {
        text: '戻す',
        style: 'destructive',
        onPress: () => setEdits((current) => current.filter((e) => e.id !== edit.id)),
      },
    ]);
  };

  return (
    <ScrollView
      className="flex-1 bg-cream"
      contentContainerClassName="px-6"
      contentContainerStyle={{ paddingTop: insets.top + 24, paddingBottom: 48 }}
    >
      <ScreenHeader title="編集履歴" description="みんなの茶葉情報の変更です" />
      {edits.length === 0 && (
        <Text className="mt-6 font-mincho text-body text-muted">変更の履歴はありません</Text>
      )}
      {edits.map((edit, index) => (
        <View key={edit.id} className="mt-4 gap-1 border-b border-divider pb-3">
          <Text className="font-mincho text-caption text-muted">
            {edit.at}　{edit.who}
          </Text>
          <Text className="font-mincho text-body text-ink">
            {edit.field}：{edit.before} → {edit.after}
          </Text>
          {index === 0 && (
            <View className="flex-row justify-end">
              <UnderlineButton title="1つ前に戻す" onPress={() => revert(edit)} />
            </View>
          )}
        </View>
      ))}
      <UnderlineButton className="mt-6 self-center" title="戻る" onPress={() => router.back()} />
    </ScrollView>
  );
}
