import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

export function TimerScreen() {
  return (
    <PlaceholderScreen
      title="抽出タイマー"
      links={[{ label: '終わり（星評価へ）', href: '/teas/sample/rate' }]}
    />
  );
}
