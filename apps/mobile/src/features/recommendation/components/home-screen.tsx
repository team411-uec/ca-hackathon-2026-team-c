import { router } from 'expo-router';
import { HomeContent } from './home-content';
import { useToday } from '../preview';

export function HomeScreen() {
  const today = useToday();
  return (
    <HomeContent
      {...today}
      onChange={() => router.push('/home/mood')}
      onTea={(teaId) => router.push({ pathname: '/teas/[teaId]', params: { teaId } })}
    />
  );
}
