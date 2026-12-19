import { ScreenHeader } from '@/components/ui/screen-header';
import { FormSelectRow } from '@/components/ui/form-row';
import { ContainerPicker, containerLabel } from './container-picker';
import { RemainingRatioSlider } from './remaining-ratio-slider';
import { StockFrame } from './stock-background';
import { useState } from 'react';
import { TextInput, Pressable, ScrollView, Text, View } from 'react-native';

import { Minus, Plus } from 'lucide-react-native';
import colors from '@/theme/colors';
import { TextField } from '@/components/ui/text-field';
import { UnderlineButton } from '@/components/ui/underline-button';

import {
  remainingGrams,
  remainingDisplay,
  validOpenedDate,
  type LotEditValues,
} from '../logic/lot-editor';

type Props = {
  teaName: string;
  isSaving?: boolean;
  initialContainersOpen?: boolean;
  initialValues: LotEditValues;
  onSave: (values: LotEditValues) => void;
  onCancel: () => void;
};

/** 個数は直接入力と1個ずつの補正に対応する。 */
function BagAmount({
  count,
  onChange,
  onEmptyChange,
}: {
  count: number;
  onChange: (count: number) => void;
  /** 欄が空のとき true。空のまま保存すると0個になってしまうので、親が保存を止める */
  onEmptyChange: (empty: boolean) => void;
}) {
  const [empty, setEmpty] = useState(false);
  const updateEmpty = (next: boolean) => {
    setEmpty(next);
    onEmptyChange(next);
  };
  const adjust = (delta: number) => {
    updateEmpty(false);
    onChange(count + delta);
  };
  return (
    <View className="flex-row items-center justify-between mx-5 py-10">
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="残り個数を減らす"
        hitSlop={4}
        className="size-10 rounded-full border border-stockControl items-center justify-center"
        accessibilityState={{ disabled: count === 0 }}
        disabled={count === 0}
        onPress={() => adjust(-1)}
      >
        <Minus color={colors.ink} size={20} />
      </Pressable>
      <View className="flex-row items-center flex-1 justify-center">
        <TextInput
          className="font-mincho text-[52px] text-right text-ink p-0 shrink"
          style={{ width: Math.min(126, Math.max(35, String(count).length * 31)) }}
          accessibilityLabel="残り個数"
          keyboardType="number-pad"
          maxLength={4}
          selectTextOnFocus
          value={empty ? '' : String(count)}
          onChangeText={(value) => {
            if (/^\d*$/.test(value)) {
              updateEmpty(!value);
              onChange(Number(value));
            }
          }}
        />
        <Text className="font-mincho text-[52px] text-ink"> 個</Text>
      </View>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="残り個数を増やす"
        hitSlop={4}
        className="size-10 rounded-full border border-stockControl items-center justify-center"
        accessibilityState={{ disabled: count >= 9999 }}
        disabled={count >= 9999}
        onPress={() => adjust(1)}
      >
        <Plus color={colors.ink} size={20} />
      </Pressable>
    </View>
  );
}

/** 在庫の入力画面。見た目と編集操作だけを担当し、保存処理は呼び出し元に任せる。 */
export function LotEditForm({
  teaName,
  isSaving = false,
  initialContainersOpen = false,
  initialValues,
  onSave,
  onCancel,
}: Props) {
  const [values, setValues] = useState(initialValues);
  // 1杯分の使用量が未設定（0）の在庫は、欄を空にして出す。空のまま保存しても、使用量は送らず未設定のまま
  const gramsUnset = initialValues.amount.kind === 'leaf' && initialValues.amount.gramsPerCup === 0;
  const [grams, setGrams] = useState(
    initialValues.amount.kind === 'leaf' && !gramsUnset
      ? String(initialValues.amount.gramsPerCup)
      : '',
  );
  const [showContainers, setShowContainers] = useState(initialContainersOpen);
  const [bagEmpty, setBagEmpty] = useState(false);
  const gramValue = Number(grams);
  const gramEmptyOk = gramsUnset && grams === '';
  const gramValid =
    values.amount.kind === 'bag' ||
    gramEmptyOk ||
    (/^\d+(?:\.\d+)?$/.test(grams) && Number.isFinite(gramValue) && gramValue > 0);
  const dateValid = validOpenedDate(values.openedDate);
  const displayAmount =
    values.amount.kind === 'leaf' && gramValid && !gramEmptyOk
      ? { ...values.amount, gramsPerCup: gramValue }
      : values.amount;
  return (
    <View className="flex-1 bg-cream">
      <ScrollView
        className="flex-1"
        showsVerticalScrollIndicator={false}
        keyboardShouldPersistTaps="handled"
        contentContainerClassName="px-6 pt-20 pb-24"
      >
        <ScreenHeader title="在庫の編集" onBack={onCancel} />
        <Text className="mt-3 font-mincho text-body text-muted">選択した茶葉</Text>
        <Text
          className="font-mincho-bold text-stat text-ink mb-3"
          numberOfLines={1}
          adjustsFontSizeToFit
        >
          {teaName}
        </Text>
        <View className="border-y border-divider py-3">
          {values.amount.kind === 'bag' ? (
            <>
              <Text className="mt-16 font-mincho text-option text-ink">残り個数</Text>
              <BagAmount
                count={values.amount.count}
                onChange={(count) => setValues({ ...values, amount: { kind: 'bag', count } })}
                onEmptyChange={setBagEmpty}
              />
              {bagEmpty && (
                <Text accessibilityRole="alert" className="font-mincho text-note text-rust">
                  個数を入力してください
                </Text>
              )}
            </>
          ) : (
            <>
              <RemainingRatioSlider
                step={1}
                value={Number(values.amount.remainingPercent.toFixed(2))}
                onChange={(remainingPercent) =>
                  setValues((v) =>
                    v.amount.kind === 'leaf'
                      ? { ...v, amount: { ...v.amount, remainingPercent } }
                      : v,
                  )
                }
              />
              <View className="flex-row border-t border-divider mt-2 pt-2">
                <View className="flex-1">
                  <Text className="font-mincho text-body text-muted">内容量</Text>
                  <Text className="font-mincho text-lead text-ink">
                    {values.amount.totalGrams} g
                  </Text>
                </View>
                <View className="flex-1">
                  <Text className="font-mincho text-body text-muted">残りの量</Text>
                  <Text className="font-mincho text-lead text-ink">
                    {Number(
                      remainingGrams(
                        values.amount.totalGrams,
                        values.amount.remainingPercent,
                      ).toFixed(2),
                    )}{' '}
                    g
                  </Text>
                </View>
                <View className="flex-1">
                  <Text className="font-mincho text-body text-muted">残り杯数</Text>
                  <Text className="font-mincho text-lead text-ink">
                    {gramValid && !gramEmptyOk ? remainingDisplay(displayAmount) : '—'} 杯
                  </Text>
                </View>
              </View>
              <TextField
                className="mt-1"
                label="1杯あたりの使用量（g）"
                value={grams}
                onChangeText={setGrams}
                keyboardType="decimal-pad"
                error={gramValid ? undefined : '0より大きい数値を入力してください'}
              />
            </>
          )}
        </View>
        <View className="flex-row items-center justify-between flex-wrap border-b border-divider py-3">
          <Text className="font-mincho text-body text-ink">開封日（任意）</Text>
          <TextInput
            className="text-right font-mincho text-body text-muted py-0"
            style={{ width: 150 }}
            accessibilityLabel="開封日（任意）"
            maxLength={10}
            placeholderTextColor={colors.muted}
            value={values.openedDate}
            placeholder="YYYY-MM-DD"
            autoCorrect={false}
            onChangeText={(openedDate) =>
              setValues({ ...values, openedDate: openedDate.replaceAll('/', '-') })
            }
          />
        </View>
        {!dateValid && (
          <Text accessibilityRole="alert" className="font-mincho text-note text-rust">
            正しい日付を入力してください
          </Text>
        )}
        <FormSelectRow
          label="保存容器（任意）"
          value={containerLabel(values.storage)}
          onPress={() => setShowContainers(true)}
        />
        <View className="flex-row justify-end mt-3">
          <UnderlineButton
            title={isSaving ? '保存中…' : '保存する'}
            disabled={isSaving || !gramValid || !dateValid || bagEmpty}
            onPress={() => onSave({ ...values, amount: displayAmount })}
          />
        </View>
      </ScrollView>
      <StockFrame />
      <ContainerPicker
        visible={showContainers}
        value={values.storage}
        onClose={() => setShowContainers(false)}
        onSelect={(storage) => setValues({ ...values, storage })}
      />
    </View>
  );
}
