import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

export function HomeScreen() {
  return (
    <PlaceholderScreen
      title="今日のおすすめ"
      links={[
        { label: 'おすすめを変える', href: '/home/mood' },
        { label: '候補の茶葉（仮）', href: '/teas/sample' },
      ]}
    />
  );
}
