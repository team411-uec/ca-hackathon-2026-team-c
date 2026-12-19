import { useRouter } from 'expo-router';
import { Alert, ScrollView, Text } from 'react-native';

import { useLots } from '@/features/inventory';

import { useAuth } from '../hooks/use-auth';
import { shouldWarnGuestStockLoss } from '../logic/auth-status';
import { EmailOtpForm } from './email-otp-form';

/** 「この端末の在庫は引き継がれません」と確かめる。続けるなら true */
function confirmGuestStockLoss() {
  return new Promise<boolean>((resolve) => {
    Alert.alert(
      'この端末の在庫は引き継がれません',
      'ゲストで登録した在庫は、ログインしたアカウントの在庫と一緒になりません。残すときは、先に設定からメールアドレスを登録してください',
      [
        { text: 'キャンセル', style: 'cancel', onPress: () => resolve(false) },
        { text: 'ログインする', style: 'destructive', onPress: () => resolve(true) },
      ],
      // Android で枠の外を押して閉じたときも、送らない
      { cancelable: true, onDismiss: () => resolve(false) },
    );
  });
}

/**
 * メールアドレスでログイン（docs/screens.md）。確かめられると別のユーザーのセッションに入れ替わり、
 * AuthProvider がキャッシュを消して loading に戻す。確かめられたら、この画面は閉じる
 */
export function LoginScreen() {
  const router = useRouter();
  const { account } = useAuth();
  const lots = useLots();
  // 好みの登録の前でも数える。在庫の数が分からないときは確かめる側にそろえる
  const warns = shouldWarnGuestStockLoss(account, lots.data?.length);

  return (
    <ScrollView
      className="flex-1 bg-cream"
      contentContainerClassName="gap-6 px-6 py-6"
      contentInsetAdjustmentBehavior="automatic"
      keyboardShouldPersistTaps="handled"
      automaticallyAdjustKeyboardInsets
    >
      <Text className="font-mincho text-body text-muted">
        登録したメールアドレスに、6桁の確認コードを送ります
      </Text>
      <EmailOtpForm
        flow="login"
        confirmBeforeSend={warns ? confirmGuestStockLoss : undefined}
        // 別のユーザーになると振り分けで閉じるが、同じユーザーのままのときは閉じないので、ここで閉じる
        onVerified={() => {
          if (router.canGoBack()) router.back();
        }}
      />
    </ScrollView>
  );
}
