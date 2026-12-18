import { Image as ExpoImage, type ImageProps } from 'expo-image';
import { useState } from 'react';
import { Pressable, ScrollView, Text, TextInput, View } from 'react-native';

import colors from '@/theme/colors';
import { Button } from '@/components/ui/button';
import { CountStepper } from '@/components/ui/count-stepper';
import { UnderlineButton } from '@/components/ui/underline-button';
import { StockFrame, StockPhoto } from './stock-background';

import { formatTimer } from '../logic/timer';

export type StockItem = {
  id: string;
  teaId: string;
  name: string;
  remainingCups: number;
  capacity: number;
  unit: '杯' | '個';
  deteriorated: boolean;
  steepSeconds: number;
  image?: ImageProps['source'];
};

type StockListProps = {
  lots: StockItem[];
  onAdjust?: (id: string, delta: number) => void;
  onSearch: () => void;
  onAdd: () => void;
  onSelect: (lotId: string) => void;
  onDetails: (teaId: string) => void;
  onBrew?: (lotId: string, seconds: number, cups: number) => void;
  emptyMessage?: string;
  initialExpandedId?: string;
};

const CARD_HEIGHT = 78;
const stamp = require('@/assets/images/inventory/stamp.svg');
const plus = require('@/assets/images/inventory/plus.svg');
const headingLine = require('@/assets/images/inventory/heading-line.svg');

/** Figma の印章素材を矢印カードの内側に重ねる。 */
function DeteriorationStamp() {
  return (
    <>
      <View
        style={{
          position: 'absolute',
          left: 75,
          top: -12,
          width: 133.2,
          height: 133.2,
          transform: [{ rotate: '-5deg' }],
        }}
      >
        <ExpoImage
          source={stamp}
          contentFit="contain"
          style={{ position: 'absolute', left: 12.6, top: 12.6, width: 108, height: 108 }}
        />
        <View
          className="absolute bg-rust opacity-30"
          style={{ left: 43.2, top: 51.3, width: 50.4, height: 0.9 }}
        />
        <Text
          className="absolute font-mincho-bold text-rust text-center"
          style={{ left: 14.4, top: 52.2, width: 104.4, fontSize: 18.9 }}
          numberOfLines={1}
        >
          劣化注意
        </Text>
        <View
          className="absolute bg-rust opacity-30"
          style={{ left: 43.2, top: 81.9, width: 50.4, height: 0.9 }}
        />
      </View>
      <View
        className="absolute bg-paper"
        style={{ left: 78, top: 0, width: 154, height: 37, opacity: 0.94 }}
      />
    </>
  );
}

/** 共通ボタンでは影と面が一体のため、連結線が通る在庫カードだけ分けて描画する。 */
function StockCard({ lot, open, onPress }: { lot: StockItem; open: boolean; onPress: () => void }) {
  const [width, setWidth] = useState(379);
  const narrow = width < 365;
  const amount = `残り ${lot.remainingCups} ${lot.unit}`;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ expanded: open }}
      accessibilityLabel={`${lot.name} ${amount}`}
      accessibilityHint={lot.deteriorated ? '劣化注意' : undefined}
      onPress={onPress}
      onLayout={(event) => setWidth(event.nativeEvent.layout.width)}
      className="active:opacity-70"
      style={{ height: CARD_HEIGHT, marginLeft: -11, marginRight: 25 }}
    >
      <View pointerEvents="none" style={{ position: 'absolute', left: -4, right: -4, height: 86 }}>
        <ExpoImage
          source={require('@/assets/images/inventory/stock-shadow.svg')}
          contentFit="fill"
          style={{ width: '100%', height: 86 }}
        />
      </View>
      {open && (
        <View
          pointerEvents="none"
          className="absolute top-1/2 h-px bg-ink"
          style={{ left: width * (192 / 379), right: -25, transform: [{ translateY: -0.5 }] }}
        />
      )}
      <View pointerEvents="none" className="absolute inset-0 overflow-hidden">
        <View className="absolute left-0 inset-y-0 bg-paper" style={{ right: 39 }} />
        <View
          className="absolute right-0"
          style={{
            borderLeftWidth: 39,
            borderTopWidth: 39,
            borderBottomWidth: 39,
            borderColor: 'transparent',
            borderLeftColor: colors.paper,
          }}
        />
        {lot.deteriorated && <DeteriorationStamp />}
        <View
          className="absolute overflow-hidden bg-ink"
          style={{ left: -21, top: -7, width: 92, height: 92, transform: [{ rotate: '-45deg' }] }}
        >
          {lot.image && (
            <ExpoImage source={lot.image} contentFit="cover" style={{ width: 92, height: 92 }} />
          )}
        </View>
        <Text
          numberOfLines={1}
          className="absolute font-mincho text-subtitle text-ink"
          style={{ left: 90, right: 45, top: 0 }}
        >
          {lot.name}
        </Text>
        <Text
          numberOfLines={1}
          adjustsFontSizeToFit
          className="absolute font-mincho text-ink"
          style={{
            right: 32,
            top: 28,
            width: Math.max(50, Math.min(141, width - (lot.deteriorated ? 228 : 130))),
            fontSize: Math.min(
              narrow ? 24 : 32,
              Math.max(
                14,
                (width - (lot.deteriorated ? 228 : 130)) /
                  (3.6 + String(lot.remainingCups).length * 0.55),
              ),
            ),
          }}
        >
          {amount}
        </Text>
        {open && (
          <View
            className="absolute rounded-full bg-ink"
            style={{
              right: 23,
              top: '50%',
              width: 10,
              height: 10,
              transform: [{ translateY: -5 }],
            }}
          />
        )}
      </View>
    </Pressable>
  );
}

function RemainingControl({
  lot,
  onAdjust,
  onSelect,
}: {
  lot: StockItem;
  onAdjust?: (delta: number) => void;
  onSelect: () => void;
}) {
  const label = lot.unit === '杯' ? '残り杯数' : '残り個数';
  const [draft, setDraft] = useState<string | null>(null);
  const commit = () => {
    if (draft) {
      const next = Math.min(lot.capacity, Number(draft));
      if (next !== lot.remainingCups) onAdjust?.(next - lot.remainingCups);
    }
    setDraft(null);
  };
  const button = (delta: -1 | 1) => {
    const disabled = delta < 0 ? lot.remainingCups === 0 : lot.remainingCups >= lot.capacity;
    return (
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={label + (delta < 0 ? 'を減らす' : 'を増やす')}
        accessibilityState={{ disabled }}
        disabled={disabled}
        onPress={() => onAdjust?.(delta)}
        hitSlop={3}
        className="border-stockControl rounded-full items-center justify-center active:opacity-60"
        style={{ width: 39, height: 39, borderWidth: 0.8 }}
      >
        <Text className="font-mincho text-[27px] text-stockCount">{delta < 0 ? '−' : '＋'}</Text>
      </Pressable>
    );
  };
  return (
    <View className="flex-row items-center flex-wrap" style={{ marginTop: 31, gap: 17 }}>
      <Pressable accessibilityRole="button" accessibilityLabel="在庫を編集" onPress={onSelect}>
        <Text className="font-mincho text-subtitle text-ink">{label}</Text>
      </Pressable>
      <View className="flex-row items-center gap-[18px]">
        {button(-1)}
        <View className="flex-row items-center">
          <TextInput
            accessibilityLabel={label + 'を直接編集'}
            keyboardType="number-pad"
            selectTextOnFocus
            returnKeyType="done"
            maxLength={String(lot.capacity).length}
            value={draft ?? String(lot.remainingCups)}
            onChangeText={(text) => {
              if (/^\d*$/.test(text)) setDraft(text);
            }}
            onBlur={commit}
            style={{
              width: Math.max(1, (draft ?? String(lot.remainingCups)).length) * 15,
              height: 39,
            }}
            className="font-mincho text-[25px] text-stockCount p-0 text-center"
          />
          <Text className="font-mincho text-[25px] text-stockCount"> {lot.unit}</Text>
        </View>
        {button(1)}
      </View>
    </View>
  );
}

function ExpandedStock({
  lot,
  onSelect,
  onAdjust,
  onDetails,
  onBrew,
}: {
  lot: StockItem;
  onAdjust?: (delta: number) => void;
  onSelect: () => void;
  onDetails: () => void;
  onBrew?: (seconds: number, cups: number) => void;
}) {
  const [seconds, setSeconds] = useState(lot.steepSeconds);
  const [cups, setCups] = useState(1);
  const [editTime, setEditTime] = useState(false);
  const maximum = Math.max(1, Math.floor(lot.remainingCups));
  const canBrew = lot.remainingCups > 0;
  const [width, setWidth] = useState(393);
  const inset = Math.min(29, width * 0.074);
  return (
    <View
      className="border-b border-ink"
      style={{ paddingLeft: inset, paddingTop: 18, paddingBottom: 12 }}
      onLayout={(e) => setWidth(e.nativeEvent.layout.width)}
    >
      <Text className="font-mincho text-subtitle text-ink" style={{ height: 32 }}>
        蒸らし時間設定
      </Text>
      <Pressable
        accessibilityRole="button"
        accessibilityState={{ expanded: editTime }}
        accessibilityLabel="蒸らし時間と淹れる杯数を変更する"
        onPress={() => setEditTime(!editTime)}
        className="flex-row items-center"
        style={{ marginTop: -16, height: 150 }}
      >
        <ExpoImage
          source={require('@/assets/images/inventory/stock-timer.svg')}
          style={{ width: 64, height: 64 }}
        />
        <Text
          adjustsFontSizeToFit
          numberOfLines={1}
          className="text-ink font-mincho text-center"
          style={{
            fontSize: Math.min(96, (width - 2 * inset - 76) * 0.375),
            lineHeight: 150,
            transform: [{ translateY: -5 }],
            marginLeft: -4,
            width: width - 2 * inset - 76,
          }}
        >
          {formatTimer(seconds)}
        </Text>
      </Pressable>
      {editTime && (
        <View className="gap-3 pb-5" style={{ paddingRight: inset }}>
          <CountStepper
            value={seconds}
            onChange={setSeconds}
            min={1}
            max={1800}
            unit="秒"
            label="蒸らし時間"
            className="self-center"
          />
          <View className="flex-row items-center justify-between flex-wrap">
            <Text className="font-mincho text-body text-ink">淹れる杯数</Text>
            <CountStepper
              label="淹れる杯数"
              value={Math.min(cups, maximum)}
              onChange={setCups}
              min={1}
              max={maximum}
            />
          </View>
          <View className="flex-row justify-between flex-wrap">
            <UnderlineButton title="在庫を編集" onPress={onSelect} />
            <UnderlineButton title="詳しく見る" onPress={onDetails} />
          </View>
        </View>
      )}
      <View style={{ marginLeft: Math.max(0, width - inset - 252), marginTop: -9 }}>
        <UnderlineButton
          title="紅茶を入れる"
          size="large"
          disabled={!canBrew || !onBrew}
          onPress={() => onBrew?.(seconds, Math.min(cups, maximum))}
        />
      </View>
      {onAdjust ? (
        <RemainingControl lot={lot} onAdjust={onAdjust} onSelect={onSelect} />
      ) : (
        <UnderlineButton title="在庫を編集" onPress={onSelect} className="mt-4" />
      )}
    </View>
  );
}

/** 在庫一覧。表示と操作の通知だけを担当し、API や画面遷移に依存しない。 */
export function StockList({
  lots,
  onSearch,
  onAdjust,
  onAdd,
  onSelect,
  onDetails,
  onBrew,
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
            onPress={onSearch}
            className="pb-0.5 border-b border-ink"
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
          {lots.map((lot) => {
            const open = expandedId === lot.id;
            return (
              <View key={lot.id} style={{ marginBottom: open ? 33 : 19 }}>
                {/* 上の連結線から下の罫線まで、矢印の影より背面に一枚だけ敷く。 */}
                {open && (
                  <View
                    pointerEvents="none"
                    className="absolute inset-x-0 bottom-0 bg-cream/50"
                    style={{ top: CARD_HEIGHT / 2 }}
                  />
                )}
                <StockCard
                  lot={lot}
                  open={open}
                  onPress={() => setExpandedId(open ? undefined : lot.id)}
                />
                {open && (
                  <ExpandedStock
                    onAdjust={onAdjust ? (delta) => onAdjust(lot.id, delta) : undefined}
                    lot={lot}
                    onSelect={() => onSelect(lot.id)}
                    onDetails={() => onDetails(lot.teaId)}
                    onBrew={onBrew ? (seconds, cups) => onBrew(lot.id, seconds, cups) : undefined}
                  />
                )}
              </View>
            );
          })}
          {lots.length === 0 && (
            <Text className="font-mincho text-body text-ink px-6 pb-6">{emptyMessage}</Text>
          )}
          <View style={{ marginTop: 4, marginLeft: -11, marginRight: 25 }}>
            <Button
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
        </View>
      </ScrollView>
      <StockFrame />
    </View>
  );
}
