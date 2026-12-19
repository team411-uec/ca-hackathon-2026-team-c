import { Modal, Pressable, Text, View } from 'react-native';

/** 保存容器の選択肢。値は DB の inventory_lots.container と同じ。並びは画面の表示順 */
export const CONTAINERS = [
  { value: 'can', label: '缶' },
  { value: 'zip_bag', label: 'チャック付き袋' },
  { value: 'clip_bag', label: '元の袋（クリップ留め）' },
  { value: 'box', label: '箱' },
  { value: 'sachet', label: '個包装' },
] as const;

export type Container = (typeof CONTAINERS)[number]['value'];

/** API から来た文字列が、決まった保存容器のどれかか */
export function isContainer(value: string | null): value is Container {
  return CONTAINERS.some((c) => c.value === value);
}

/** 保存容器の表示名。未設定なら「未設定」 */
export function containerLabel(value: Container | null): string {
  return CONTAINERS.find((c) => c.value === value)?.label ?? '未設定';
}

type ContainerPickerProps = {
  /** 開いているか */
  visible: boolean;
  /** いま選んでいる保存容器。未設定なら null */
  value: Container | null;
  /** 選んだとき。「未設定」を選んだら null。選んだあとは onClose も呼ぶ */
  onSelect: (value: Container | null) => void;
  /** 「閉じる」か、暗い背景を押したとき */
  onClose: () => void;
};

/**
 * 画面の下から出す保存容器の選択
 * 在庫の登録と在庫の編集で使用
 */
export function ContainerPicker({ visible, value, onSelect, onClose }: ContainerPickerProps) {
  const select = (next: Container | null) => {
    onSelect(next);
    onClose();
  };

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <View className="flex-1 justify-end">
        <Pressable
          onPress={onClose}
          accessibilityRole="button"
          accessibilityLabel="閉じる"
          className="absolute inset-0 bg-scrim"
        />
        <View className="bg-paper px-6 pb-8 pt-3.5">
          <View className="flex-row items-center justify-between pb-1">
            <Text className="font-mincho text-lead text-ink" accessibilityRole="header">
              保存容器（任意）
            </Text>
            <Pressable
              onPress={onClose}
              hitSlop={12}
              accessibilityRole="button"
              className="active:opacity-60"
            >
              <Text className="font-mincho text-body text-ink">閉じる</Text>
            </Pressable>
          </View>
          <View className="mb-1 h-px bg-rule" />
          {CONTAINERS.map((c) => (
            <Option
              key={c.value}
              label={c.label}
              selected={c.value === value}
              onPress={() => select(c.value)}
            />
          ))}
          <Option
            label="未設定"
            selected={value === null}
            muted
            last
            onPress={() => select(null)}
          />
        </View>
      </View>
    </Modal>
  );
}

type OptionProps = {
  label: string;
  selected: boolean;
  onPress: () => void;
  /** 薄く出す 未設定用 */
  muted?: boolean;
  /** 最後の行か？（区切り線を引かない） */
  last?: boolean;
};

function Option({ label, selected, onPress, muted = false, last = false }: OptionProps) {
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="radio"
      accessibilityLabel={label}
      accessibilityState={{ checked: selected }}
      className={`h-[49px] justify-center active:opacity-60 ${last ? '' : 'border-b border-rule'}`}
    >
      <Text className={`font-mincho text-option ${muted ? 'text-muted' : 'text-ink'}`}>
        {label}
      </Text>
    </Pressable>
  );
}
