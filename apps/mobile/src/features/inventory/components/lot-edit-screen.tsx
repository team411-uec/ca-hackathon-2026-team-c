import { router, useLocalSearchParams } from 'expo-router';
import { Alert, Text, View } from 'react-native';

import { ApiError } from '@/api/errors';
import { UnderlineButton } from '@/components/ui/underline-button';

import { LotEditForm } from './lot-edit-form';
import { useUpdateLot } from '../hooks/use-update-lot';
import { useLots } from '../hooks/use-stock';
import { toEditValues, toLotPatch } from '../lot-mapper';

export function LotEditScreen() {
  const { lotId } = useLocalSearchParams<{ lotId: string }>();
  const lots = useLots();
  const update = useUpdateLot();
  const lot = lots.data?.find((entry) => entry.id === lotId);

  const back = () => {
    if (router.canGoBack()) router.back();
    else router.replace('/stock');
  };

  if (lots.isPending || lots.isError || !lot)
    return (
      <View className="flex-1 bg-cream px-6 pt-20 gap-6">
        <Text className="font-mincho text-body text-ink">
          {lots.isPending
            ? '読み込み中…'
            : lots.isError
              ? '在庫を取得できませんでした。'
              : '在庫が見つかりません。'}
        </Text>
        {lots.isError && (
          <UnderlineButton
            title="再試行"
            onPress={() => {
              void lots.refetch();
            }}
          />
        )}
        <UnderlineButton title="戻る" onPress={back} />
      </View>
    );

  const initialValues = toEditValues(lot);

  return (
    <LotEditForm
      key={lot.id}
      teaName={lot.tea_name}
      initialValues={initialValues}
      isSaving={update.isPending}
      onSave={(values) => {
        if (update.isPending) return;
        const body = toLotPatch(values, initialValues);
        // 何も変えていなければ、送らずに戻る
        if (Object.keys(body).length === 0) return back();

        update.mutate(
          {
            params: { path: { lot_id: lot.id } },
            body,
          },
          {
            onSuccess: back,
            onError: (error) => {
              const body =
                error instanceof ApiError ? (error.body as { detail?: unknown } | null) : null;
              Alert.alert(
                '保存できませんでした',
                typeof body?.detail === 'string' ? body.detail : 'もう一度お試しください。',
              );
            },
          },
        );
      }}
      onCancel={back}
    />
  );
}
