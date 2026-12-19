import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Alert, ScrollView, Text } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { ScreenHeader } from '@/components/ui/screen-header';
import { StarRating } from '@/components/ui/star-rating';
import { TextField } from '@/components/ui/text-field';
import { UnderlineButton } from '@/components/ui/underline-button';

import { useTea } from '../hooks/use-tea';

/**
 * 星評価（docs/screens.md）。星3段階とメモ。
 * TODO(#40): 仮の画面。PUT /teas/{tea_id}/rating がマージされたら、保存をつなぐ（いまは保存せずに戻る）
 */
export function RateScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { teaId = '', from } = useLocalSearchParams<{ teaId: string; from?: string }>();
  const tea = useTea(teaId);
  const [rating, setRating] = useState(0);
  const [memo, setMemo] = useState('');

  const save = () => {
    Alert.alert('（仮）保存しました', '評価はまだサーバーに送っていません', [
      {
        text: 'OK',
        // 蒸らし完了から来たときは、タイマーの全画面ごと閉じてストックに戻る（docs/screens.md: 星評価 → ストック）
        onPress: () => (from === 'timer' ? router.dismissTo('/stock') : router.back()),
      },
    ]);
  };

  return (
    <ScrollView
      className="flex-1 bg-cream"
      contentContainerClassName="px-6"
      contentContainerStyle={{ paddingTop: insets.top + 24, paddingBottom: 48 }}
      keyboardShouldPersistTaps="handled"
    >
      <ScreenHeader title="星評価" description="この茶葉はいかがでしたか？" />
      <Text className="mt-6 font-mincho text-lead text-ink">{tea.data?.name ?? ' '}</Text>
      <StarRating
        className="mt-4 self-center"
        value={rating}
        max={3}
        size={44}
        onChange={setRating}
      />
      <Text className="mt-2 text-center font-mincho text-caption text-muted">
        {rating === 0 ? '星を押して選んでください' : `3段階中${rating}`}
      </Text>
      <TextField
        className="mt-8"
        label="メモ（任意）"
        placeholder="香り・合う飲み方など"
        value={memo}
        onChangeText={setMemo}
        multiline
      />
      <UnderlineButton
        className="mt-8 self-center"
        title="保存する"
        onPress={save}
        disabled={rating === 0}
      />
      <UnderlineButton className="mt-6 self-center" title="戻る" onPress={() => router.back()} />
    </ScrollView>
  );
}
