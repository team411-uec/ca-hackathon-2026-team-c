import { router } from 'expo-router';
import { HomeContent } from './home-content';
import { useTodayRecommendation } from '../hooks/use-recommendations';

export function HomeScreen() {
  const { data, isLoading, error, refetch } = useTodayRecommendation();
  return (
    <HomeContent
      items={data?.items ?? []}
      canRefresh={data?.canRefresh ?? false}
      isLoading={isLoading}
      error={error}
      onRetry={() => void refetch()}
      onChange={() => router.push('/home/mood')}
      onTea={(teaId) => router.push({ pathname: '/teas/[teaId]', params: { teaId } })}
    />
  );
}
