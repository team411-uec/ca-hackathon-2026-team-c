import { useRouter } from 'expo-router';
import { useState, type ReactNode } from 'react';
import { Alert, ScrollView, Text, View } from 'react-native';

import { UnderlineButton } from '@/components/ui/underline-button';

import { useAuth } from '../hooks/use-auth';
import { signOut } from '../hooks/use-email-auth';

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <View className="gap-3 border-b border-divider pb-5">
      <Text className="font-mincho text-subtitle text-ink" accessibilityRole="header">
        {title}
      </Text>
      {children}
    </View>
  );
}

/**
 * 設定（docs/screens.md）。ゲストなら「メールアドレスを登録」と「ログイン」、登録済みならアドレスとログアウトを出す。
 * ゲストのままログアウトすると同じアカウントに戻れないので、ログアウトは登録済みのときだけ出す
 */
export function SettingsScreen() {
  const router = useRouter();
  const { account } = useAuth();
  const [signingOut, setSigningOut] = useState(false);

  const confirmSignOut = () => {
    Alert.alert('ログアウトしますか？', '同じメールアドレスでログインすると、今の在庫に戻れます', [
      { text: 'キャンセル', style: 'cancel' },
      {
        text: 'ログアウト',
        style: 'destructive',
        onPress: async () => {
          setSigningOut(true);
          // 成功するとセッションがなくなり、新しいゲストとして始まる（この画面も閉じる）
          const ok = await signOut();
          setSigningOut(false);
          if (!ok) Alert.alert('ログアウトできませんでした', 'もう一度試してください');
        },
      },
    ]);
  };

  return (
    <ScrollView
      className="flex-1 bg-cream"
      contentContainerClassName="gap-5 px-6 py-6"
      contentInsetAdjustmentBehavior="automatic"
    >
      <Section title="アカウント">
        {account.kind === 'registered' ? (
          <>
            <Text className="font-mincho text-body text-ink">{account.email}</Text>
            <UnderlineButton title="ログアウト" onPress={confirmSignOut} isLoading={signingOut} />
          </>
        ) : (
          <>
            <Text className="font-mincho text-body text-muted">
              ゲストとして使っています。メールアドレスを登録すると、機種変更のあとも同じ在庫を使えます
            </Text>
            <UnderlineButton
              title="メールアドレスを登録 ›"
              onPress={() => router.push('/settings/email')}
            />
            <UnderlineButton title="ログイン ›" onPress={() => router.push('/login')} />
          </>
        )}
      </Section>

      <Section title="好み">
        <UnderlineButton
          title="好みの変更 ›"
          onPress={() => router.push('/settings/preferences')}
        />
      </Section>

      {/* TODO: 通知の許可（#63）。画面ができたら、ここから開く */}
      <Section title="通知">
        <UnderlineButton title="通知の許可（準備中）" disabled />
      </Section>
    </ScrollView>
  );
}
