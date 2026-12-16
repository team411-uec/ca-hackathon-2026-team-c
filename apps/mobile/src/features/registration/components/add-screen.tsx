import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

export function AddScreen() {
  return (
    <PlaceholderScreen
      title="新規追加"
      links={[
        { label: '撮る（JAN コードが一致）', href: '/stock/add/amount' },
        { label: '撮る（一致しない）', href: '/stock/add/candidates' },
        { label: '茶葉を探す', href: '/stock/add/search' },
      ]}
    />
  );
}
