import { router } from 'expo-router';
import { useEffect, useState } from 'react';
import { MoodForm, type Conditions } from './mood-form';
import { updatePreview, useToday } from '../preview';

function back() {
  if (router.canGoBack()) router.back();
  else router.replace('/home');
}
export function MoodScreen() {
  const { limited, unavailable } = useToday();
  const [pending, setPending] = useState<Conditions>();
  useEffect(() => {
    if (limited || unavailable) {
      back();
      return;
    }
    if (!pending) return;
    // モックでも再編中の表示を確認できるようにする。
    const timer = setTimeout(() => {
      updatePreview(pending);
    }, 800);
    return () => clearTimeout(timer);
  }, [pending, limited, unavailable]);
  if (limited || unavailable) return null;
  return <MoodForm busy={!!pending} onSubmit={setPending} onBack={back} />;
}
