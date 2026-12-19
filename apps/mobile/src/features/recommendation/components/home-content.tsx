import { Text, View } from 'react-native';
import { Button } from '@/components/ui/button';
import { QueryState } from '@/components/ui/query-state';
import { SectionHeading } from '@/components/ui/section-heading';
import type { Suggestion } from '../types';
import { RecommendationCard } from './recommendation-card';
import { RecommendationLayout } from './recommendation-layout';

type Props = {
  items: Suggestion[];
  /** その日まだ提案し直せるか */
  canRefresh: boolean;
  isLoading?: boolean;
  /** 読み込めなかったとき */
  error?: unknown;
  onRetry?: () => void;
  onChange: () => void;
  onTea: (id: string) => void;
};

export function HomeContent({
  items,
  canRefresh,
  isLoading = false,
  error = null,
  onRetry = () => {},
  onChange,
  onTea,
}: Props) {
  const failed = !isLoading && !!error;
  // 取り直しに失敗したときは、古い候補を残さず、エラーだけを出す
  const shown = failed ? [] : items;
  return (
    <RecommendationLayout>
      <SectionHeading title="本日のおすすめ" className="-ml-4" />
      <QueryState isLoading={isLoading} error={error} onRetry={onRetry} />
      {!isLoading && !failed && shown.length === 0 && (
        <Text className="m-6 font-mincho text-body text-ink">今日のおすすめはありません。</Text>
      )}
      {[true, false].map((inStock) => {
        const group = shown.filter((t) => t.inStock === inStock);
        if (!group.length) return null;
        return (
          <View key={String(inStock)} className="pt-3">
            <Text className="ml-5 font-mincho text-note text-muted">
              {inStock ? 'ストックから' : 'ストックにない紅茶'}
            </Text>
            {group.map((t, idx) => (
              <View key={idx} className="mb-2">
                {t.teaId ? (
                  <RecommendationCard
                    className="-ml-2"
                    showTitle={false}
                    teas={[{ id: t.teaId, name: t.name }]}
                    onPressTea={onTea}
                  />
                ) : (
                  <Text className="ml-4 font-mincho text-button text-ink">・{t.name}</Text>
                )}
                <Text className="px-6 font-mincho text-note text-ink">
                  {t.reason}
                  {'\n'}
                  {t.drink} ／ {t.brew}
                </Text>
              </View>
            ))}
          </View>
        );
      })}
      {!isLoading &&
        !failed &&
        (canRefresh ? (
          <Button
            className="mt-5 -ml-2 mr-4"
            title="今日の気分を選択する"
            subTitle="おすすめを変える"
            onPress={onChange}
          />
        ) : (
          <Text accessibilityLiveRegion="polite" className="m-6 font-mincho text-body text-ink">
            今日はここまで。明日また選べます。
          </Text>
        ))}
    </RecommendationLayout>
  );
}
