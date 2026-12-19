import { useRouter } from 'expo-router';
import { Alert, ScrollView, Text } from 'react-native';

import { useAuth } from '../hooks/use-auth';
import { EmailOtpForm } from './email-otp-form';

/** メールアドレスの登録（docs/screens.md）。ゲストのアカウントにアドレスを付けるので、ユーザー ID と在庫はそのまま */
export function EmailScreen() {
  const router = useRouter();
  const { account } = useAuth();

  return (
    <ScrollView
      className="flex-1 bg-cream"
      contentContainerClassName="gap-6 px-6 py-6"
      contentInsetAdjustmentBehavior="automatic"
      keyboardShouldPersistTaps="handled"
      automaticallyAdjustKeyboardInsets
    >
      {account.kind === 'registered' ? (
        <Text className="font-mincho text-body text-ink">{account.email} を登録しています</Text>
      ) : (
        <>
          <Text className="font-mincho text-body text-muted">
            登録すると、機種変更や再インストールのあとも、同じアドレスでログインして今の在庫を使えます。パスワードは使いません
          </Text>
          <EmailOtpForm
            flow="register"
            onVerified={() =>
              Alert.alert('登録しました', 'ほかの端末でも、このアドレスでログインできます', [
                { text: 'OK', onPress: () => router.back() },
              ])
            }
          />
        </>
      )}
    </ScrollView>
  );
}
