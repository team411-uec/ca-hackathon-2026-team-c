import { useState } from 'react';

import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

import { EMPTY_PREFERENCES } from '../logic/preferences';
import { PreferencesForm } from './preferences-form';

// TODO: 好みの登録の画面を作る（保存して、ホームへ進む）。いまは入力欄を置いてあるだけ
export function OnboardingScreen() {
  const [draft, setDraft] = useState(EMPTY_PREFERENCES);

  return (
    <PlaceholderScreen
      title="好みの登録"
      links={[{ label: 'アカウントをお持ちの方', href: '/login' }]}
    >
      <PreferencesForm value={draft} onChange={setDraft} />
    </PlaceholderScreen>
  );
}
