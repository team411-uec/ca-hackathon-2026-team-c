import { Pressable, Text, View } from 'react-native';

import { type Container, containerLabel } from './container-picker';

type StockInfoProps = {
  /** 残り杯数（API が返した値をそのまま出す） */
  remainingCups: number;
  /** 残量 g */
  remainingGrams: number;
  /** 1杯あたりの使用量 g */
  gramsPerCup: number;
  /** 開封日（YYYY-MM-DD）。未設定なら null */
  openedOn: string | null;
  /** 保存容器。未設定なら null */
  container: Container | null;
  /** 開封日を押したとき。渡すと押して変えられる形（編集用）で出す */
  onPressOpenedOn?: () => void;
  /** 保存容器を押したとき。渡すと押して変えられる形（編集用）で出す */
  onPressContainer?: () => void;
  className?: string;
};

/**
 * 在庫情報（Figma の茶葉の情報「在庫情報」）。残り杯数・残量・1杯あたりと、開封日・保存容器を出す。
 * リーフ専用。ティーバッグは残り個数を出す仕様（docs/spec.md の「在庫・残量管理」）なので、この部品は使わない。
 * onPress を渡した項目は「保存情報／編集」、渡さない項目は「保存情報／閲覧」の見た目にする
 */
export function StockInfo({
  remainingCups,
  remainingGrams,
  gramsPerCup,
  openedOn,
  container,
  onPressOpenedOn,
  onPressContainer,
  className = '',
}: StockInfoProps) {
  return (
    <View className={className}>
      <Text className="font-mincho-bold text-lead text-ink" accessibilityRole="header">
        在庫情報
      </Text>
      <View className="flex-row pb-2">
        <Stat label="残り杯数" value={`${remainingCups} 杯`} className="w-[119px]" />
        <Stat label="残量" value={`${remainingGrams} g`} className="w-[119px]" />
        <Stat label="1杯あたり" value={`${gramsPerCup} g`} className="flex-1" />
      </View>
      <View className="h-px bg-divider" />
      <View className="flex-row gap-[15px] pt-1">
        <StorageField
          label="開封日"
          value={openedOn ? openedOn.replaceAll('-', '/') : '未設定'}
          onPress={onPressOpenedOn}
        />
        <StorageField
          label="保存容器"
          value={containerLabel(container)}
          onPress={onPressContainer}
        />
      </View>
    </View>
  );
}

function Stat({ label, value, className }: { label: string; value: string; className: string }) {
  return (
    <View className={className}>
      <Text className="font-mincho text-body text-muted">{label}</Text>
      <Text className="font-mincho text-stat text-ink">{value}</Text>
    </View>
  );
}

type StorageFieldProps = {
  label: string;
  value: string;
  onPress?: () => void;
};

/** 開封日・保存容器の1項目。onPress があれば「（任意）›」と下線を付けて押せるようにする */
function StorageField({ label, value, onPress }: StorageFieldProps) {
  if (!onPress) {
    return (
      <View className="flex-1">
        <Text className="font-mincho text-body text-ink">{label}</Text>
        <Text className="font-mincho text-option text-ink">{value}</Text>
      </View>
    );
  }
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={`${label}（任意） ${value}`}
      className="flex-1 border-b border-rule pb-0.5 active:opacity-60"
    >
      {/* 狭い画面でも1行に収めるため、入りきらないときだけ文字を縮める */}
      <Text className="font-mincho text-body text-ink" numberOfLines={1} adjustsFontSizeToFit>
        {label}（任意）
      </Text>
      <Text className="font-mincho text-option text-muted">{value} ›</Text>
    </Pressable>
  );
}
