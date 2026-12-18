import { router, useLocalSearchParams } from 'expo-router';
import { Text, View } from 'react-native';

import { UnderlineButton } from '@/components/ui/underline-button';

import { LotEditForm } from './lot-edit-form';
import { updatePreviewLot, usePreviewLots } from '../preview-data';

export function LotEditScreen() {
  const { lotId } = useLocalSearchParams<{ lotId: string }>();
  const lots = usePreviewLots();
  const lot = lots.find((entry) => entry.id === lotId);
  const back = () => {
    if (router.canGoBack()) router.back();
    else router.replace('/stock');
  };
  if (!lot)
    return (
      <View className="flex-1 bg-cream px-6 pt-20 gap-6">
        <Text className="font-mincho text-body text-ink">在庫が見つかりません。</Text>
        <UnderlineButton title="戻る" onPress={back} />
      </View>
    );
  return (
    <LotEditForm
      key={lot.id}
      teaName={lot.name}
      initialValues={lot.editValues}
      onSave={(values) => {
        updatePreviewLot(lot.id, values);
        back();
      }}
      onCancel={back}
    />
  );
}
