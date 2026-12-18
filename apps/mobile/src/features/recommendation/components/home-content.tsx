import { Text, View } from 'react-native';
import { SectionHeading } from '@/components/ui/section-heading';
import { Button } from '@/components/ui/button';
import { RecommendationCard } from './recommendation-card';
import { RecommendationLayout } from './recommendation-layout';

export type Suggestion = {
  teaId?: string;
  name: string;
  reason: string;
  drink: string;
  brew: string;
  inStock: boolean;
};
type Props = {
  items: Suggestion[];
  limited: boolean;
  onChange: () => void;
  onTea: (id: string) => void;
  unavailable?: boolean;
};

export function HomeContent({ items, limited, onChange, onTea, unavailable }: Props) {
  return (
    <RecommendationLayout>
      <SectionHeading title="本日のおすすめ" className="-ml-4" />
      {items.length === 0 && (
        <Text className="m-6 font-mincho text-body text-ink">
          {unavailable ? 'おすすめを取得できません。' : '今日のおすすめはありません。'}
        </Text>
      )}
      {[true, false].map((inStock) => {
        const group = items.filter((t) => t.inStock === inStock);
        if (!group.length) return null;
        return (
          <View key={String(inStock)} className="pt-3">
            <Text className="ml-5 font-mincho text-note text-muted">
              {inStock ? 'ストックから' : 'ストックにない紅茶'}
            </Text>
            {group.map((t) => (
              <View key={t.teaId ?? t.name} className="mb-2">
                {t.teaId ? (
                  <RecommendationCard
                    className="-ml-2"
                    title=""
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
      {limited ? (
        <Text accessibilityLiveRegion="polite" className="m-6 font-mincho text-body text-ink">
          本日の再提案は利用済みです。明日またお試しください。
        </Text>
      ) : (
        !unavailable && (
          <Button
            className="mt-5 -ml-2 mr-4"
            title="今日の気分を選択する"
            subTitle="おすすめを変える"
            onPress={onChange}
          />
        )
      )}
    </RecommendationLayout>
  );
}
