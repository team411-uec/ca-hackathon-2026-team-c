import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

export function DraftScreen() {
  return (
    <PlaceholderScreen
      title="下書きの確認・修正"
      links={[{ label: '次へ', href: '/stock/add/amount' }]}
    />
  );
}
