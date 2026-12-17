import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

export function SearchScreen() {
  return (
    <PlaceholderScreen
      title="茶葉を探す"
      links={[
        { label: '在庫に追加', href: '/stock/add/amount' },
        { label: '詳しく見る', href: '/teas/sample' },
        { label: '見つからない', href: '/stock/add/manual' },
      ]}
    />
  );
}
