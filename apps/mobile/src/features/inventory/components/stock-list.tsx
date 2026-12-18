import { CirclePlus } from 'lucide-react-native';
import { Text, View } from 'react-native';

import { Button } from '@/components/ui/button';
import { SectionHeading } from '@/components/ui/section-heading';
import { UnderlineButton } from '@/components/ui/underline-button';
import colors from '@/theme/colors';

import type { LotSummary } from '../hooks/use-stock';
import { BrewSettingsCard } from './brew-settings-card';

type StockListProps = {
  lots: LotSummary[];
  /** 開いているカードの在庫ID。なければ null */
  openLotId: string | null;
  onToggle: (lotId: string) => void;
  /** 開いているカードで淹れる杯数 */
  cups: number;
  onChangeCups: (cups: number) => void;
  onBrew: (lot: LotSummary) => void;
  /** 淹れた記録を送っている間 */
  isBrewing: boolean;
  onPressDetail: (lot: LotSummary) => void;
  onPressSearch: () => void;
  onPressAdd: () => void;
};

/** 残りの表示。ティーバッグは個数、リーフは杯数（docs/spec.md の「在庫・残量管理」） */
export function remainingLabel(lot: LotSummary): string {
  return `残り${lot.remainingCount}${lot.form === 'teabag' ? '個' : '杯'}`;
}

/** ストック画面の中身（Figma の「編集・追加画面」）。データの取得は StockScreen が持つ */
export function StockList({
  lots,
  openLotId,
  onToggle,
  cups,
  onChangeCups,
  onBrew,
  isBrewing,
  onPressDetail,
  onPressSearch,
  onPressAdd,
}: StockListProps) {
  return (
    <View>
      <View className="flex-row items-end justify-between pr-6">
        <SectionHeading title="私の紅茶" />
        <UnderlineButton title="茶葉を探す ›" onPress={onPressSearch} />
      </View>

      <View className="mt-8 gap-6">
        {lots.length === 0 && (
          <Text className="px-6 font-mincho text-body text-muted">
            まだ茶葉がありません。「新規で追加」から登録してください
          </Text>
        )}
        {lots.map((lot) => {
          const open = lot.id === openLotId;
          return (
            <View key={lot.id}>
              <Button
                subTitle={lot.teaName}
                title={remainingLabel(lot)}
                showPicture
                isAccordion
                isAccordionOpen={open}
                isStale={lot.isStale}
                onPress={() => onToggle(lot.id)}
                className="-ml-1 mr-4"
              />
              {open && (
                <View className="border-b border-ink px-6 pb-5 pt-4">
                  <BrewSettingsCard
                    steepSeconds={lot.steepSeconds}
                    cups={cups}
                    maxCups={lot.remainingCount}
                    onChangeCups={onChangeCups}
                    onBrew={() => onBrew(lot)}
                    isBrewing={isBrewing}
                  />
                  <View className="mt-4 flex-row justify-end">
                    <UnderlineButton title="詳しく見る ›" onPress={() => onPressDetail(lot)} />
                  </View>
                </View>
              )}
            </View>
          );
        })}
        <Button
          title="新規で追加"
          showPicture
          rightIcon={<CirclePlus size={32} color={colors.ink} strokeWidth={1} />}
          onPress={onPressAdd}
          className="-ml-1 mr-4"
        />
      </View>
    </View>
  );
}
