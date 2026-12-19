import { Image as ExpoImage } from 'expo-image';
import { useState, type ReactNode } from 'react';
import { Pressable, ScrollView, Text, View } from 'react-native';

import { Button } from '@/components/ui/button';
import { CountStepper } from '@/components/ui/count-stepper';
import { UnderlineButton } from '@/components/ui/underline-button';

import type { StockItem } from '../types';
import { BrewSettingsCard } from './brew-settings-card';
import { StockFrame, StockPhoto } from './stock-background';

type StockListProps = {
  lots: StockItem[];
  onSearch: () => void;
  onAdd: () => void;
  /** 「在庫を編集」を押したとき */
  onSelect: (lotId: string) => void;
  /** 「詳しく見る」を押したとき */
  onDetails: (teaId: string) => void;
  /**
   * 「紅茶を入れる」を押したとき。減らす在庫はサーバーが決めるので、茶葉の id を渡す。
   * steepSeconds は、一覧で蒸らし時間を変えたときだけ入る（変えていなければ茶葉の標準の秒数が使われる）
   */
  onBrew?: (teaId: string, cups: number, steepSeconds: number | undefined) => void;
  /** 淹れた記録を送っている間 */
  isBrewing?: boolean;
  /** 読み込み中・失敗の表示（QueryState）を、一覧の上に出す */
  status?: ReactNode;
  emptyMessage?: string;
  initialExpandedId?: string;
};

const plus = require('@/assets/images/inventory/plus.svg');
const headingLine = require('@/assets/images/inventory/heading-line.svg');

/** カードを開いたときの中身。蒸らし時間・淹れる杯数・紅茶を入れる（docs/screens.md の「ストック」） */
function ExpandedStock({
  lot,
  isBrewing,
  onSelect,
  onDetails,
  onBrew,
}: {
  lot: StockItem;
  isBrewing: boolean;
  onSelect: () => void;
  onDetails: () => void;
  onBrew?: (cups: number, steepSeconds: number | undefined) => void;
}) {
  // 蒸らし時間は、変えたときだけ持つ。変えていなければ、淹れた記録の応答の秒数（茶葉の標準）をタイマーに使う
  const [edited, setEdited] = useState<number>();
  const [editTime, setEditTime] = useState(false);
  const [cups, setCups] = useState(1);
  const seconds = edited ?? lot.steepSeconds;
  // 淹れられるのは残りまで。残りが0でも1杯は選べるが、足りなければバックエンドが弾く。
  // 残りが分からない（1杯分の使用量が未設定）ときは、淹れずに在庫の編集へ案内する
  const unknown = lot.remainingCups === null;
  const maxCups = Math.max(1, Math.floor(lot.remainingCups ?? 1));

  return (
    <View className="border-b border-ink px-6 pb-5 pt-5">
      <BrewSettingsCard
        steepSeconds={seconds}
        onPressSteepTime={() => setEditTime((open) => !open)}
        cups={Math.min(cups, maxCups)}
        maxCups={maxCups}
        onChangeCups={setCups}
        onBrew={() => onBrew?.(Math.min(cups, maxCups), edited)}
        isBrewing={isBrewing || !onBrew || unknown}
      />
      {unknown && (
        <Text className="mt-2 font-mincho text-note text-rust">
          残りの量が分かりません。「在庫を編集」で1杯分の使用量を入れてください
        </Text>
      )}
      {editTime && (
        <View className="mt-4 items-center">
          <CountStepper
            label="蒸らし時間"
            value={seconds}
            onChange={setEdited}
            min={1}
            max={1800}
            unit="秒"
          />
        </View>
      )}
      <View className="mt-6 flex-row flex-wrap justify-between gap-y-2">
        <UnderlineButton title="在庫を編集" onPress={onSelect} />
        <UnderlineButton title="詳しく見る" onPress={onDetails} />
      </View>
    </View>
  );
}

/** 在庫一覧。表示と操作の通知だけを担当し、API や画面遷移に依存しない。 */
export function StockList({
  lots,
  onSearch,
  onAdd,
  onSelect,
  onDetails,
  onBrew,
  isBrewing = false,
  status,
  emptyMessage = 'まだ紅茶がありません。',
  initialExpandedId,
}: StockListProps) {
  const [listWidth, setListWidth] = useState(393);
  const compact = listWidth < 356;
  const [expandedId, setExpandedId] = useState<string | undefined>(initialExpandedId);
  return (
    <View
      onLayout={(e) => setListWidth(e.nativeEvent.layout.width)}
      className="flex-1 overflow-hidden bg-cream"
    >
      <StockPhoto />
      <ScrollView
        showsVerticalScrollIndicator={false}
        className="flex-1 w-full"
        contentContainerStyle={{ paddingTop: 60, paddingBottom: 56 }}
      >
        <View className="flex-row items-end justify-between pr-6" style={{ height: 56 }}>
          <View className="justify-end overflow-hidden shrink" style={{ width: 190, height: 56 }}>
            <Text
              accessibilityRole="header"
              className="ml-[17px] font-mincho text-ink"
              style={{ fontSize: compact ? 32 : 40 }}
              adjustsFontSizeToFit
              numberOfLines={1}
            >
              私の紅茶
            </Text>
            <ExpoImage
              source={headingLine}
              contentFit="contain"
              style={{ position: 'absolute', left: -27, bottom: 0, width: 217, height: 1 }}
            />
          </View>
          <Pressable
            accessibilityRole="button"
            // 「›」まで読み上げられないよう、読み上げる名前を付ける
            accessibilityLabel="茶葉を探す"
            hitSlop={{ top: 12, bottom: 12, left: 8, right: 8 }}
            onPress={onSearch}
            className="pb-0.5 border-b border-ink active:opacity-60"
          >
            <Text
              className="font-mincho text-ink"
              style={{ fontSize: compact ? 19 : 22 }}
              numberOfLines={1}
            >
              茶葉を探す ›
            </Text>
          </Pressable>
        </View>
        <View style={{ paddingTop: 34 }}>
          {status}
          {lots.map((lot) => {
            const open = expandedId === lot.id;
            return (
              <View key={lot.id} className={open ? 'mb-8' : 'mb-5'}>
                <Button
                  className="-ml-3 mr-6"
                  subTitle={lot.name}
                  title={`残り ${lot.remainingCups ?? '—'} ${lot.unit}`}
                  leftImage={lot.image}
                  showPicture
                  isStale={lot.deteriorated}
                  isAccordion
                  isAccordionOpen={open}
                  onPress={() => setExpandedId(open ? undefined : lot.id)}
                />
                {open && (
                  <ExpandedStock
                    lot={lot}
                    isBrewing={isBrewing}
                    onSelect={() => onSelect(lot.id)}
                    onDetails={() => onDetails(lot.teaId)}
                    onBrew={
                      onBrew ? (cups, seconds) => onBrew(lot.teaId, cups, seconds) : undefined
                    }
                  />
                )}
              </View>
            );
          })}
          {lots.length === 0 && (
            <Text className="font-mincho text-body text-ink px-6 pb-6">{emptyMessage}</Text>
          )}
          <Button
            className="-ml-3 mr-6 mt-1"
            title="新規で追加"
            showPicture
            rightIcon={
              !compact && (
                <ExpoImage
                  source={plus}
                  contentFit="contain"
                  style={{ width: 32, height: 32, marginRight: -8 }}
                />
              )
            }
            onPress={onAdd}
          />
        </View>
      </ScrollView>
      <StockFrame />
    </View>
  );
}
