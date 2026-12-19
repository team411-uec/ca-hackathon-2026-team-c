import { useFocusEffect, useLocalSearchParams, useRouter } from 'expo-router';
import { useCallback, useRef } from 'react';
import { Alert, BackHandler, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { type ApiErrorKind, toApiErrorKind } from '@/api/errors';
import { SectionHeading } from '@/components/ui/section-heading';
import { TextCard } from '@/components/ui/text-card';
import { UnderlineButton } from '@/components/ui/underline-button';

import { useCountdown } from '../hooks/use-countdown';
import { useCancelBrew } from '../hooks/use-stock';
import { useTip } from '../hooks/use-tip';
import type { TimerParams } from '../logic/brew-timer-params';
import { SteepComplete } from './steep-complete';
import { TimerCard } from './timer-card';

/** Tips を入れ替えられなかった理由（docs/frontend.md の「エラーと AI が使えないときの分岐」） */
function swapErrorMessage(kind: ApiErrorKind) {
  switch (kind) {
    case 'network':
      return '通信できるところで、もう一度試してください';
    case 'not_found':
      return 'ほかの Tips が見つかりませんでした';
    default:
      return 'いまは入れ替えられません。あとでもう一度試してください';
  }
}

/** 抽出タイマーと蒸らし完了（Figma の蒸らしタイマー画面・蒸らし完了画面） */
export function TimerScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const params = useLocalSearchParams<TimerParams>();
  const total = Number(params.steepSeconds) || 0;
  const { remaining, pausedRemainingMs, endsAt, paused, done, togglePause } = useCountdown(total);
  const cancelBrew = useCancelBrew();
  // tip が空文字（承認済みの Tips がない）や空白だけのときは、Tips がないものとして扱う
  const tip = useTip(params.tip?.trim() ?? '');

  const swapTip = () =>
    tip.swap((error) =>
      Alert.alert('入れ替えられませんでした', swapErrorMessage(toApiErrorKind(error))),
    );

  // 全画面を閉じて、開いたときのストックに戻る
  const backToStock = () => router.dismissTo('/stock');

  const confirmCancel = () => {
    Alert.alert('取り消しますか？', '淹れた記録を消して、減らした残りを元に戻します', [
      { text: 'やめる', style: 'cancel' },
      {
        text: '取り消す',
        style: 'destructive',
        onPress: () => {
          // 送っている間に、もう一度取り消さない
          if (cancelBrew.isPending) return;
          cancelBrew.mutate(
            { params: { path: { brew_id: params.brewId } } },
            {
              onSuccess: backToStock,
              onError: (error) => {
                // 409 は取り消し済み、404 は記録がもうないので、どちらも取り消せたものとして戻る。
                // ここで戻らないと、gestureEnabled: false と BackHandler のせいでタイマーから抜けられなくなる
                const kind = toApiErrorKind(error);
                if (kind === 'conflict' || kind === 'not_found') return backToStock();
                Alert.alert('取り消せませんでした', '通信できるところで、もう一度試してください');
              },
            },
          );
        },
      },
    ]);
  };

  // Android の戻るボタンでは閉じない。gestureEnabled: false は iOS のスワイプにしか効かないため、ここで止める。
  // 閉じるのは取り消しと「ストックに戻る」だけ（docs/frontend.md）。蒸らし中は取り消すかを聞き、終わっていればストックに戻る。
  // 描き直しのたびに付け直さないよう、押されたときの処理は ref から最新のものを読む
  const onBack = useRef(() => {});
  onBack.current = () => (done ? backToStock() : confirmCancel());
  useFocusEffect(
    useCallback(() => {
      const subscription = BackHandler.addEventListener('hardwareBackPress', () => {
        onBack.current();
        return true;
      });
      return () => subscription.remove();
    }, []),
  );

  return (
    <ScrollView
      className="flex-1 bg-cream"
      contentContainerStyle={{ paddingTop: insets.top + 24, paddingBottom: 48 }}
    >
      <SectionHeading title={done ? '蒸らし完了' : '蒸らし中'} size="medium" />

      <View className="mt-5 px-6">
        {done ? (
          <SteepComplete
            teaName={params.teaName}
            total={total}
            onBackToStock={backToStock}
            onRate={() =>
              router.push({
                pathname: '/teas/[teaId]/rate',
                params: { teaId: params.teaId, from: 'timer' },
              })
            }
          />
        ) : (
          <TimerCard
            teaName={params.teaName}
            remaining={remaining}
            total={total}
            endsAt={endsAt}
            remainingMs={pausedRemainingMs}
            status={paused ? 'PAUSED' : 'STEEPING'}
            pauseLabel={paused ? '再開' : '一時停止'}
            onPause={togglePause}
            onCancel={confirmCancel}
          />
        )}
      </View>

      <TextCard className="mt-10" title="Tips">
        {tip.tip ? (
          <View className="gap-3">
            <Text className="font-mincho text-body text-ink">{tip.tip}</Text>
            <View className="flex-row justify-end">
              <UnderlineButton title="ほかの Tips" onPress={swapTip} isLoading={tip.isPending} />
            </View>
          </View>
        ) : (
          // 承認済みの Tips が1件もないと、淹れたときの応答の tip は null になる（docs/api.md）。入れ替えても 404 なので押させない
          <Text className="font-mincho text-body text-ink">Tips はまだありません</Text>
        )}
      </TextCard>
      <TextCard className="mt-6" title="お茶の情報一覧" headingSize="medium">
        <Text className="font-mincho text-body text-ink">{params.teaSummary}</Text>
      </TextCard>
    </ScrollView>
  );
}
