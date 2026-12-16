import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

export function SettingsScreen() {
  return (
    <PlaceholderScreen
      title="設定"
      links={[
        { label: '好みの変更', href: '/settings/preferences' },
        { label: 'メールアドレスの登録', href: '/settings/email' },
        { label: 'ログイン', href: '/login' },
      ]}
    />
  );
}
