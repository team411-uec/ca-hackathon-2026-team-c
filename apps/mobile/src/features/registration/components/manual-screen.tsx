import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

export function ManualScreen() {
  return (
    <PlaceholderScreen
      title="手入力で新しい茶葉"
      links={[{ label: '次へ', href: '/stock/add/amount' }]}
    />
  );
}
