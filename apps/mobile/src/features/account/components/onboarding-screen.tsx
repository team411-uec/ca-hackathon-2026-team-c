import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

import { PreferencesForm } from './preferences-form';

export function OnboardingScreen() {
  return (
    <PlaceholderScreen
      title="好みの登録"
      links={[{ label: 'アカウントをお持ちの方', href: '/login' }]}
    >
      <PreferencesForm />
    </PlaceholderScreen>
  );
}
