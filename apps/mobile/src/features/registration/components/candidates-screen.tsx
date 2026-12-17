import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

export function CandidatesScreen() {
  return (
    <PlaceholderScreen
      title="候補の選択"
      links={[
        { label: '候補を選ぶ', href: '/stock/add/amount' },
        { label: '該当なし', href: '/stock/add/draft' },
      ]}
    />
  );
}
