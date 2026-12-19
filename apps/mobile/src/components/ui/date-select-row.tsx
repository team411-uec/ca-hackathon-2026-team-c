import DateTimePicker from '@expo/ui/community/datetime-picker';
import { useState } from 'react';
import { Modal, Platform, Pressable, Text, View } from 'react-native';

import colors from '@/theme/colors';

import { formatDateValue, fromDateValue, toDateValue } from './date-value';
import { FormSelectRow } from './form-row';
import { UnderlineButton } from './underline-button';

type DateSelectRowProps = {
  label: string;
  /** 選んだ日付（YYYY-MM-DD。API の date 型と同じ）。未設定は null */
  value: string | null;
  /** 「決める」を押したとき日付を、「未設定に戻す」を押したとき null を渡す */
  onChange: (value: string | null) => void;
  /** 未設定のときに出す文字 */
  placeholder?: string;
  /** 選べる最後の日。開封日のように先の日付を選ばせないときは今日を渡す */
  maximumDate?: Date;
  /** 選べる最初の日 */
  minimumDate?: Date;
  className?: string;
};

/**
 * 押すと下からカレンダーを出して、日付を1つ選ぶ行（Figma の残量の入力の「開封日（任意） … 未設定 ›」）。
 * カレンダーは @expo/ui の DateTimePicker（iOS は SwiftUI、Android は Jetpack Compose）。
 * どちらでも同じシートに埋め込んで出し、「未設定に戻す」で空にできるようにする
 */
export function DateSelectRow({
  label,
  value,
  onChange,
  placeholder = '未設定',
  maximumDate,
  minimumDate,
  className = '',
}: DateSelectRowProps) {
  const [open, setOpen] = useState(false);
  // シートの中で動かしている日付。「決める」まで onChange は呼ばない
  const [draft, setDraft] = useState<Date>(() => new Date());

  const show = () => {
    const current = value ? fromDateValue(value) : null;
    // 未設定なら今日から。今日が選べる範囲の外なら、範囲の端に寄せる
    let start = current ?? new Date();
    if (maximumDate && start > maximumDate) start = maximumDate;
    if (minimumDate && start < minimumDate) start = minimumDate;
    setDraft(start);
    setOpen(true);
  };

  const close = () => setOpen(false);

  return (
    <>
      <FormSelectRow
        className={`border-b border-divider ${className}`}
        label={label}
        value={value ? (formatDateValue(value) ?? undefined) : undefined}
        placeholder={placeholder}
        onPress={show}
      />
      <Modal visible={open} transparent animationType="fade" onRequestClose={close}>
        <View className="flex-1 justify-end">
          <Pressable
            onPress={close}
            accessibilityRole="button"
            accessibilityLabel="閉じる"
            className="absolute inset-0 bg-scrim"
          />
          <View className="bg-paper px-6 pb-8 pt-3.5">
            <View className="flex-row items-center justify-between pb-1">
              <Text className="font-mincho text-lead text-ink" accessibilityRole="header">
                {label}
              </Text>
              <Pressable
                onPress={close}
                hitSlop={12}
                accessibilityRole="button"
                className="active:opacity-60"
              >
                <Text className="font-mincho text-body text-ink">閉じる</Text>
              </Pressable>
            </View>
            <View className="mb-2 h-px bg-rule" />
            {Platform.OS === 'web' ? (
              // @expo/ui の DateTimePicker は Web では何も出さない（Storybook の Web 版で見るときだけ）
              <Text className="py-6 font-mincho text-body text-muted">
                Web ではカレンダーを出せません。端末で確かめてください
              </Text>
            ) : (
              <DateTimePicker
                value={draft}
                mode="date"
                // iOS はカレンダー（graphical）、Android はシートに埋め込む（既定のダイアログにしない）
                display="inline"
                presentation="inline"
                locale="ja_JP"
                accentColor={colors.ink}
                themeVariant="light"
                maximumDate={maximumDate}
                minimumDate={minimumDate}
                onValueChange={(_, date) => setDraft(date)}
              />
            )}
            <View className="mt-3 flex-row items-center justify-between">
              <UnderlineButton
                title="未設定に戻す"
                onPress={() => {
                  onChange(null);
                  close();
                }}
              />
              <UnderlineButton
                title="決める ›"
                onPress={() => {
                  onChange(toDateValue(draft));
                  close();
                }}
              />
            </View>
          </View>
        </View>
      </Modal>
    </>
  );
}
