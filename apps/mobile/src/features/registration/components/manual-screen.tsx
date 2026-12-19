import { useRouter } from 'expo-router';
import { useRef, useState } from 'react';
import { Alert, Keyboard, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { toApiErrorKind } from '@/api/errors';
import { FormTextRow, type FormTextInputHandle } from '@/components/ui/form-row';
import { KeyboardToolbar } from '@/components/ui/keyboard-toolbar';
import { ScreenHeader } from '@/components/ui/screen-header';
import { TasteScaleRow } from '@/components/ui/taste-scale-row';
import { UnderlineButton } from '@/components/ui/underline-button';

import { useCreateTea } from '../hooks/use-create-tea';
import { useRegistrationFlow } from '../hooks/use-registration-flow';
import {
  emptyManualTea,
  toNewTeaRequest,
  validateManualTea,
  type ManualTeaErrors,
  type ManualTeaForm,
} from '../logic/new-tea';
import { TeaFormKindRow } from './tea-form-kind-row';

const TOOLBAR_ID = 'manual-tea-form';
// 帯は欄ごとに1つずつ作る。1つを全部の欄で共有すると、最初の欄にしか出ないことがあった（実機で確認）
const toolbarId = (index: number) => `${TOOLBAR_ID}-${index}`;
/** キーボードで順に移る文字の欄（画面の上から） */
const TEXT_FIELD_COUNT = 4;

/** 茶葉を作れなかった理由（docs/frontend.md の「エラーと AI が使えないときの分岐」） */
function createErrorMessage(error: unknown) {
  switch (toApiErrorKind(error)) {
    case 'network':
      return '通信できるところで、もう一度試してください';
    case 'invalid':
      return '入力を確かめて、もう一度試してください';
    default:
      return 'いまは登録できません。少し待ってから、もう一度試してください';
  }
}

/** 手入力で新しい茶葉（Figma の手入力追加）。自分専用の茶葉として保存し、残量の入力へ進む */
export function ManualScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const flow = useRegistrationFlow();
  const createTea = useCreateTea();
  const [input, setInput] = useState<ManualTeaForm>(emptyManualTea);
  const [errors, setErrors] = useState<ManualTeaErrors>({});
  const fields = useRef<(FormTextInputHandle | null)[]>([]);

  // 文字の欄を、キーボードの「次へ」と帯の「前・次」で順に移る
  const moveTo = (index: number) => fields.current[index]?.focus();
  const fieldProps = (index: number) => ({
    ref: (el: FormTextInputHandle | null) => {
      fields.current[index] = el;
    },
    inputAccessoryViewID: toolbarId(index),
    returnKeyType: index === TEXT_FIELD_COUNT - 1 ? ('done' as const) : ('next' as const),
    // 「次へ」でキーボードを閉じずに、次の欄へ移す
    submitBehavior: 'submit' as const,
    onSubmitEditing: () =>
      index === TEXT_FIELD_COUNT - 1 ? Keyboard.dismiss() : moveTo(index + 1),
  });

  const set = <K extends keyof ManualTeaForm>(key: K, value: ManualTeaForm[K]) => {
    setInput((prev) => ({ ...prev, [key]: value }));
    // 直し始めたら、その欄の誤りは消す
    if (key === 'name' || key === 'form') setErrors((prev) => ({ ...prev, [key]: undefined }));
  };

  // 作れた茶葉と、そのときの本文。戻ってもう一度押したとき、同じ入力なら作り直さずに進める
  const created = useRef<{ key: string; teaId: string } | null>(null);

  const goToAmount = (teaId: string) => {
    flow.update({ selectedTeaId: teaId });
    router.push('/stock/add/amount');
  };

  const submit = () => {
    // 送っている間に、もう一度作らない
    if (createTea.isPending) return;
    const found = validateManualTea(input);
    setErrors(found);
    if (Object.keys(found).length > 0) return;
    const body = toNewTeaRequest(input);
    const key = JSON.stringify(body);
    if (created.current?.key === key) return goToAmount(created.current.teaId);
    createTea.mutate(
      { body },
      {
        onSuccess: (tea) => {
          created.current = { key, teaId: tea.id };
          goToAmount(tea.id);
        },
        onError: (error) => Alert.alert('登録できませんでした', createErrorMessage(error)),
      },
    );
  };

  return (
    <>
      <ScrollView
        className="flex-1 bg-cream"
        contentContainerClassName="px-6"
        contentContainerStyle={{ paddingTop: insets.top + 24, paddingBottom: 48 }}
        keyboardShouldPersistTaps="handled"
        // 下の欄や送信ボタンがキーボードに隠れないよう、キーボードの高さだけ余白を足す
        automaticallyAdjustKeyboardInsets
      >
        <ScreenHeader title="手入力する" onBack={() => router.back()} />

        <FormTextRow
          label="茶葉の名称"
          {...fieldProps(0)}
          layout="stacked"
          className="mt-3"
          placeholder="商品名を入力"
          value={input.name}
          onChangeText={(text) => set('name', text)}
        />
        {errors.name && <ErrorText>{errors.name}</ErrorText>}
        <FormTextRow
          label="メーカー"
          {...fieldProps(1)}
          placeholder="メーカー名"
          value={input.maker}
          onChangeText={(text) => set('maker', text)}
        />
        <FormTextRow
          label="産地"
          {...fieldProps(2)}
          placeholder="産地を入力"
          value={input.originCountry}
          onChangeText={(text) => set('originCountry', text)}
        />
        <FormTextRow
          label="フレーバー"
          {...fieldProps(3)}
          placeholder="香りの種類"
          value={input.flavorName}
          onChangeText={(text) => set('flavorName', text)}
        />
        <TeaFormKindRow value={input.form} onChange={(form) => set('form', form)} />
        {errors.form && <ErrorText>{errors.form}</ErrorText>}

        {/* TODO: Figma の「香り」（選択する ›）は、teas に香りの列がなく API が受けないので、まだ出さない */}
        <View className="mt-4 gap-3 border-b border-divider pb-4">
          <TasteScaleRow label="コク" value={input.body} onChange={(v) => set('body', v)} />
          <TasteScaleRow
            label="渋み"
            value={input.astringency}
            onChange={(v) => set('astringency', v)}
          />
          <TasteScaleRow
            label="甘み"
            value={input.sweetness}
            onChange={(v) => set('sweetness', v)}
          />
        </View>

        <View className="mt-4 flex-row justify-end">
          <UnderlineButton
            title="残量の入力へ ›"
            onPress={submit}
            isLoading={createTea.isPending}
          />
        </View>
      </ScrollView>
      {/* InputAccessoryView は、RN の例と同じく ScrollView の外に置く */}
      {Array.from({ length: TEXT_FIELD_COUNT }, (_, index) => (
        <KeyboardToolbar
          key={index}
          nativeID={toolbarId(index)}
          onPrevious={index > 0 ? () => moveTo(index - 1) : undefined}
          onNext={index < TEXT_FIELD_COUNT - 1 ? () => moveTo(index + 1) : undefined}
          onDone={() => Keyboard.dismiss()}
        />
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
