import { Text, View } from 'react-native';

import { InfoField } from '@/components/ui/info-field';
import { StarRating } from '@/components/ui/star-rating';
import { UnderlineButton } from '@/components/ui/underline-button';
import { isContainer, StockInfo } from '@/features/inventory';

import type { TeaDetail as Tea } from '../hooks/use-tea';
import { TasteProfile } from './taste-profile';

type TeaDetailProps = {
  tea: Tea;
  onPressEdit: () => void;
  /** 星評価の画面へ */
  onPressRate: () => void;
  /** 編集履歴へ（MVP 外の画面。ないとき非表示） */
  onPressHistory?: () => void;
  onPressBack: () => void;
  /** 在庫がないときの「ストックに追加」 */
  onPressAddStock: () => void;
};

/** 茶葉の情報の中身（Figma の「茶葉の情報｜保存情報表示試作」）。データの取得は TeaDetailScreen が持つ */
export function TeaDetail({
  tea,
  onPressEdit,
  onPressRate,
  onPressHistory,
  onPressBack,
  onPressAddStock,
}: TeaDetailProps) {
  const { stock } = tea;

  return (
    <View>
      <InfoField label="名称" value={tea.name} emphasized />
      <View className="mt-3 flex-row">
        <InfoField className="flex-1" label="産地" value={tea.origin} />
        <InfoField className="flex-1" label="フレーバー" value={tea.flavor} />
      </View>

      <View className="mt-2 h-px bg-divider" />
      <TasteProfile
        className="mt-2"
        aroma={tea.aroma}
        body={tea.body}
        astringency={tea.astringency}
        sweetness={tea.sweetness}
      />

      <View className="mt-4 h-px bg-divider" />
      {stock?.form === 'leaf' &&
      stock.remainingCount !== null &&
      stock.remainingGrams !== null &&
      stock.gramsPerCup !== null ? (
        <StockInfo
          className="mt-2"
          remainingCups={stock.remainingCount}
          remainingGrams={stock.remainingGrams}
          gramsPerCup={stock.gramsPerCup}
          openedOn={stock.openedOn}
          container={isContainer(stock.container) ? stock.container : null}
        />
      ) : (
        <View className="mt-2 gap-2">
          <Text className="font-mincho-bold text-lead text-ink" accessibilityRole="header">
            在庫情報
          </Text>
          {!stock ? (
            <>
              <Text className="font-mincho text-body text-muted">在庫はありません</Text>
              <View className="flex-row justify-end">
                <UnderlineButton title="ストックに追加 ›" onPress={onPressAddStock} />
              </View>
            </>
          ) : stock.form === 'leaf' ? (
            // 1杯分の量が決まっていないリーフは、杯数を出せないのでグラムだけ出す
            <>
              <InfoField
                label="残り量"
                value={stock.remainingGrams === null ? '—' : `${stock.remainingGrams} g`}
              />
              <Text className="font-mincho text-body text-muted">
                1杯分の量が決まっていないので、残り杯数は出せません
              </Text>
            </>
          ) : (
            <InfoField
              label="残り個数"
              value={stock.remainingCount === null ? '—' : `${stock.remainingCount} 個`}
            />
          )}
        </View>
      )}

      <View className="mt-2 h-px bg-rule" />
      <View className="mt-2 flex-row items-center justify-between">
        <Text className="font-mincho text-subtitle text-ink">あなたの評価</Text>
        <StarRating value={tea.rating} max={3} label="あなたの評価" />
      </View>
      <View className="mt-2 flex-row justify-end">
        <UnderlineButton title="評価する ›" onPress={onPressRate} />
      </View>

      <View className="mt-4 flex-row justify-between">
        <View className="flex-row gap-6">
          <UnderlineButton title="編集する" onPress={onPressEdit} />
          {onPressHistory && <UnderlineButton title="編集履歴" onPress={onPressHistory} />}
        </View>
        <UnderlineButton title="戻る" onPress={onPressBack} />
      </View>
    </View>
  );
}
