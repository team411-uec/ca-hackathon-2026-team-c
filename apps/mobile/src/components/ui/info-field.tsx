import { Text, View } from 'react-native';

type InfoFieldProps = {
  /** 小さな見出し（例: 産地） */
  label: string;
  /** 値。空なら「—」を出す */
  value?: string | null;
  /** 茶葉の名前のように、値を大きく太くする */
  emphasized?: boolean;
  className?: string;
};

/** 「産地 / スリランカ」のような、見出しと値の組（Figma の茶葉の情報） */
export function InfoField({ label, value, emphasized = false, className = '' }: InfoFieldProps) {
  const shown = value?.trim() ? value : '—';
  return (
    <View className={className} accessible accessibilityLabel={`${label} ${shown}`}>
      <Text className="font-mincho text-body text-muted">{label}</Text>
      <Text
        className={`mt-0.5 text-ink ${emphasized ? 'font-mincho-bold text-stat' : 'font-mincho text-subtitle'}`}
      >
        {shown}
      </Text>
    </View>
  );
}
