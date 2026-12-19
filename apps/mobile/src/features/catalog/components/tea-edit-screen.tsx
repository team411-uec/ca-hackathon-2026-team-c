import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Alert, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { QueryState } from '@/components/ui/query-state';
import { ScreenHeader } from '@/components/ui/screen-header';
import { TasteScaleRow } from '@/components/ui/taste-scale-row';
import { TextField } from '@/components/ui/text-field';
import { UnderlineButton } from '@/components/ui/underline-button';

import { useTea } from '../hooks/use-tea';
import {
  splitEdits,
  type Destination,
  type SharedField,
  type TeaEditValues,
} from '../logic/tea-edit';
import { DestinationToggle } from './destination-toggle';

const TEXT_FIELDS: { field: 'name' | 'maker' | 'origin' | 'flavor'; label: string }[] = [
  { field: 'name', label: '名称' },
  { field: 'maker', label: 'メーカー' },
  { field: 'origin', label: '産地' },
  { field: 'flavor', label: 'フレーバー' },
];

const TASTE_FIELDS: { field: 'body' | 'astringency' | 'sweetness'; label: string }[] = [
  { field: 'body', label: 'コク' },
  { field: 'astringency', label: '渋み' },
  { field: 'sweetness', label: '甘み' },
];

/**
 * 茶葉情報の編集（docs/screens.md）。項目ごとに「自分用メモ」か「みんなの茶葉情報」かを選ぶ。口当たり・感想は自分用メモだけ。
 * TODO(#43, #44): 仮の画面。PATCH /teas/{tea_id} と PUT /teas/{tea_id}/notes がマージされたら、保存をつなぐ（いまは送らずに戻る）
 * TODO(#43): 自分専用の茶葉（手入力で作った茶葉）は、保存先を選ばせず、その茶葉に直接保存する（docs/spec.md）。GET /teas/{tea_id} で自分専用かが分かったら、2択を隠して全項目を「みんなの情報」扱いにする
 * TODO(#44): 「口当たり・感想」の初期値は、いまは空欄。つなぐときは、GET の自分用メモを初期値にする（空で上書きしない）
 */
export function TeaEditScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { teaId = '' } = useLocalSearchParams<{ teaId: string }>();
  const tea = useTea(teaId);

  return (
    <ScrollView
      className="flex-1 bg-cream"
      contentContainerClassName="px-6"
      contentContainerStyle={{ paddingTop: insets.top + 24, paddingBottom: 48 }}
      keyboardShouldPersistTaps="handled"
    >
      <ScreenHeader title="茶葉情報の編集" description="項目ごとに、保存先を選べます" />
      <QueryState isLoading={tea.isLoading} error={tea.error} onRetry={() => tea.refetch()} />
      {tea.data && (
        <EditForm
          original={{
            name: tea.data.name,
            maker: tea.data.maker ?? '',
            origin: tea.data.origin ?? '',
            flavor: tea.data.flavor ?? '',
            body: tea.data.body,
            astringency: tea.data.astringency,
            sweetness: tea.data.sweetness,
            impression: '',
          }}
          onDone={() => router.back()}
        />
      )}
      <UnderlineButton className="mt-6 self-center" title="戻る" onPress={() => router.back()} />
    </ScrollView>
  );
}

function EditForm({ original, onDone }: { original: TeaEditValues; onDone: () => void }) {
  const [draft, setDraft] = useState(original);
  const [destinations, setDestinations] = useState<Partial<Record<SharedField, Destination>>>({});
  const set = <K extends keyof TeaEditValues>(field: K, value: TeaEditValues[K]) =>
    setDraft((current) => ({ ...current, [field]: value }));
  const destinationOf = (field: SharedField): Destination => destinations[field] ?? 'note';
  const setDestination = (field: SharedField) => (value: Destination) =>
    setDestinations((current) => ({ ...current, [field]: value }));

  const { shared, notes } = splitEdits(original, draft, destinations);
  const changed = Object.keys(shared).length + Object.keys(notes).length;

  const save = () => {
    Alert.alert(
      '（仮）保存しました',
      `みんなの茶葉情報 ${Object.keys(shared).length}件、自分用メモ ${Object.keys(notes).length}件。まだサーバーには送っていません`,
      [{ text: 'OK', onPress: onDone }],
    );
  };

  return (
    <View className="mt-4 gap-5">
      {TEXT_FIELDS.map(({ field, label }) => (
        <View key={field} className="gap-2">
          <TextField label={label} value={draft[field]} onChangeText={(v) => set(field, v)} />
          <DestinationToggle
            label={label}
            value={destinationOf(field)}
            onChange={setDestination(field)}
          />
        </View>
      ))}

      <View className="gap-2">
        {TASTE_FIELDS.map(({ field, label }) => (
          <View key={field} className="gap-1.5">
            <TasteScaleRow label={label} value={draft[field]} onChange={(v) => set(field, v)} />
            <DestinationToggle
              label={label}
              value={destinationOf(field)}
              onChange={setDestination(field)}
            />
          </View>
        ))}
      </View>

      <View className="gap-1">
        <TextField
          label="口当たり・感想"
          placeholder="あなただけに表示されます"
          value={draft.impression}
          onChangeText={(v) => set('impression', v)}
          multiline
        />
        <Text className="font-mincho text-caption text-muted">
          主観の項目は、自分用メモにだけ保存します
        </Text>
      </View>

      <UnderlineButton
        className="mt-2 self-center"
        title="保存する"
        onPress={save}
        disabled={changed === 0}
      />
    </View>
  );
}
