import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Alert, Keyboard, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { $api } from '@/api/client';
import { ApiError, toApiErrorKind } from '@/api/errors';
import { CountStepper } from '@/components/ui/count-stepper';
import { DateSelectRow } from '@/components/ui/date-select-row';
import { FormSelectRow, FormTextRow } from '@/components/ui/form-row';
import { InfoField } from '@/components/ui/info-field';
import { KeyboardToolbar } from '@/components/ui/keyboard-toolbar';
import { QueryState } from '@/components/ui/query-state';
import { ScreenHeader } from '@/components/ui/screen-header';
import { UnderlineButton } from '@/components/ui/underline-button';
import {
  type Container,
  ContainerPicker,
  containerLabel,
  isContainer,
  RemainingRatioSlider,
} from '@/features/inventory';

import { useCreateLot } from '../hooks/use-create-lot';
import { useRegistrationFlow } from '../hooks/use-registration-flow';
import { useSelectedTeaId } from '../hooks/use-selected-tea-id';
import {
  initialLotInput,
  MAX_COUNT,
  remainingGramsPreview,
  toNewLotRequest,
  validateLotInput,
  type LotInput,
  type LotInputErrors,
} from '../logic/new-lot';

const TOOLBAR_TOTAL = 'amount-total-g';
const TOOLBAR_CUP = 'amount-grams-per-cup';

/** 在庫を足せなかった理由（docs/frontend.md の「エラーと AI が使えないときの分岐」） */
function createErrorMessage(error: unknown) {
  // 在庫の API の業務上の 422 は detail が文字列で返り、toApiErrorKind では invalid に分けられない。
  // 待っても直らないので、入力の誤りと同じ案内にする
  if (error instanceof ApiError && error.status === 422) {
    return '入力を確かめて、もう一度試してください';
  }
  switch (toApiErrorKind(error)) {
    case 'network':
      return '通信できるところで、もう一度試してください';
    case 'not_found':
      return 'この茶葉が見つかりません。茶葉を選び直してください';
    case 'invalid':
      return '入力を確かめて、もう一度試してください';
    default:
      return 'いまは登録できません。少し待ってから、もう一度試してください';
  }
}

/** 個数・残りの割合の入力（Figma の残量入力）。選んだ茶葉に在庫を足して、ストックへ戻る */
export function AmountScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const flow = useRegistrationFlow();
  const teaId = useSelectedTeaId();
  const createLot = useCreateLot();
  const tea = $api.useQuery(
    'get',
    '/v1/teas/{tea_id}',
    { params: { path: { tea_id: teaId ?? '' } } },
    {
      enabled: Boolean(teaId),
      // 404・422 はやり直しても変わらないので、すぐ「見つかりません」を出す。通信できないときだけ3回までやり直す
      retry: (count, error) => toApiErrorKind(error) === 'network' && count < 3,
    },
  );
  // 入力欄の値は、茶葉から決めた初期値に、直した分を重ねて持つ。
  // 読み込み中も同じ ScrollView を出し続けるのは、あとから作ると、ナビの見出しの高さ分の余白が付かないため（実機で確認）
  const [edits, setEdits] = useState<Partial<LotInput>>({});
  const [errors, setErrors] = useState<LotInputErrors>({});
  const [containerOpen, setContainerOpen] = useState(false);
  const input: LotInput | null = tea.data ? { ...initialLotInput(tea.data), ...edits } : null;

  const set = <K extends keyof LotInput>(key: K, value: LotInput[K]) => {
    setEdits((prev) => ({ ...prev, [key]: value }));
    // 直し始めたら、その欄の誤りは消す
    if (key === 'totalG' || key === 'gramsPerCup' || key === 'count') {
      setErrors((prev) => ({ ...prev, [key]: undefined }));
    }
  };

  const submit = () => {
    // 送っている間に、もう一度足さない
    if (!teaId || !input || createLot.isPending) return;
    const found = validateLotInput(input);
    setErrors(found);
    if (Object.keys(found).length > 0) return;
    createLot.mutate(
      { body: toNewLotRequest(teaId, input) },
      {
        onSuccess: () => {
          // 先に画面を閉じる。reset を先に呼ぶと、閉じる前の一瞬だけ茶葉が消えて「茶葉が選ばれていません」が出る
          router.dismissTo('/stock');
          flow.reset();
        },
        onError: (error) => Alert.alert('登録できませんでした', createErrorMessage(error)),
      },
    );
  };

  const notFound = !teaId || toApiErrorKind(tea.error) === 'not_found';
  const container = input && isContainer(input.container) ? input.container : null;
  const remaining = input ? remainingGramsPreview(input.totalG, input.remainingPercent) : null;

  return (
    <>
      <ScrollView
        className="flex-1 bg-cream"
        contentContainerClassName="px-6"
        contentContainerStyle={{
          paddingTop: insets.top + 24,
          // 下に浮かぶタブバーに「登録する」が隠れないよう、その分の余白を取る
          paddingBottom: insets.bottom + 120,
        }}
        keyboardShouldPersistTaps="handled"
        automaticallyAdjustKeyboardInsets
      >
        <ScreenHeader title="残量の入力" onBack={() => router.back()} />

        {notFound ? (
          <View className="mt-6 gap-4">
            <Text className="font-mincho text-body text-ink">茶葉が選ばれていません。</Text>
            <View className="flex-row">
              <UnderlineButton
                title="茶葉を探す ›"
                onPress={() => router.replace('/stock/add/search')}
              />
            </View>
          </View>
        ) : !input || !tea.data ? (
          <QueryState isLoading={tea.isLoading} error={tea.error} onRetry={tea.refetch} />
        ) : (
          <>
            {/* カメラの JAN 照合で茶葉が決まったときは、認識した茶葉だと分かるようにして、誤認識なら戻れると伝える */}
            <InfoField
              className="mt-3"
              label={flow.state.recognizedTeaName ? '認識した茶葉' : '選択した茶葉'}
              value={tea.data.name}
              emphasized
            />
            {flow.state.recognizedTeaName && (
              <Text className="mt-1 font-mincho text-note text-muted">
                違う茶葉のときは、「‹ 戻る」で撮り直してください
              </Text>
            )}
            <View className="mt-3 h-px bg-divider" />
            <InfoField
              className="mt-3"
              label="茶葉の形状"
              value={input.form === 'leaf' ? 'リーフ' : 'ティーバッグ'}
            />

            {input.form === 'leaf' ? (
              <>
                <RemainingRatioSlider
                  className="mt-4"
                  value={input.remainingPercent}
                  onChange={(percent) => set('remainingPercent', percent)}
                />
                <View className="mt-3 border-t border-divider">
                  <FormTextRow
                    label="内容量（g）"
                    inputAccessoryViewID={TOOLBAR_TOTAL}
                    keyboardType="decimal-pad"
                    placeholder="例 60"
                    value={input.totalG}
                    onChangeText={(text) => set('totalG', text)}
                  />
                  {errors.totalG && <ErrorText>{errors.totalG}</ErrorText>}
                  <FormTextRow
                    label="1杯分の使用量（g）"
                    inputAccessoryViewID={TOOLBAR_CUP}
                    keyboardType="decimal-pad"
                    placeholder="例 2.5"
                    value={input.gramsPerCup}
                    onChangeText={(text) => set('gramsPerCup', text)}
                  />
                  {errors.gramsPerCup && <ErrorText>{errors.gramsPerCup}</ErrorText>}
                  <InfoField
                    className="mt-2"
                    label="残りの量"
                    value={remaining === null ? null : `${Math.round(remaining * 10) / 10} g`}
                  />
                </View>
              </>
            ) : (
              <>
                <Text className="mt-4 font-mincho text-lead text-ink">残り個数</Text>
                <CountStepper
                  className="mt-3 justify-center"
                  label="個数"
                  unit="個"
                  min={1}
                  max={MAX_COUNT}
                  boxed
                  value={input.count}
                  onChange={(count) => set('count', count)}
                />
                {errors.count && <ErrorText>{errors.count}</ErrorText>}
              </>
            )}

            <DateSelectRow
              className="mt-3 border-t"
              label="開封日（任意）"
              value={input.openedOn}
              onChange={(openedOn) => set('openedOn', openedOn)}
              // 開封日は先の日付にならない
              maximumDate={new Date()}
            />
            <FormSelectRow
              className="border-b border-divider"
              label="保存容器（任意）"
              value={container ? containerLabel(container) : undefined}
              placeholder="未設定"
              onPress={() => setContainerOpen(true)}
            />

            <View className="mt-4 flex-row justify-end">
              <UnderlineButton
                title="登録する ›"
                onPress={submit}
                isLoading={createLot.isPending}
              />
            </View>
          </>
        )}
      </ScrollView>
      <ContainerPicker
        visible={containerOpen}
        value={container}
        onSelect={(value: Container | null) => set('container', value)}
        onClose={() => setContainerOpen(false)}
      />
      {/* InputAccessoryView は ScrollView の外に置く。g の欄は数字だけのキーボードで「完了」がないので、帯で閉じられるようにする */}
      {[TOOLBAR_TOTAL, TOOLBAR_CUP].map((id) => (
        <KeyboardToolbar key={id} nativeID={id} onDone={() => Keyboard.dismiss()} />
      ))}
    </>
  );
}

function ErrorText({ children }: { children: string }) {
  return (
    // Figma は白黒なので、誤りは色ではなく「※」で目立たせる
    <Text
      className="mt-1 font-mincho text-note text-ink"
      accessibilityRole="alert"
      accessibilityLiveRegion="polite"
    >
      ※ {children}
    </Text>
  );
}
