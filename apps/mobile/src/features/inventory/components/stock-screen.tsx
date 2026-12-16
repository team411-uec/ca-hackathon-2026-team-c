import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

export function StockScreen() {
  return (
    <PlaceholderScreen
      title="ストック"
      links={[
        { label: '新規で追加', href: '/stock/add' },
        { label: '紅茶を入れる（仮）', href: '/stock/timer' },
        { label: '在庫の編集（仮）', href: '/stock/sample' },
        { label: '詳しく見る（仮）', href: '/teas/sample' },
      ]}
    />
  );
}
