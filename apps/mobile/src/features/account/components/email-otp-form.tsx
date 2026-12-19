import { useRouter } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import { Alert, Platform, Text, TextInput, View } from 'react-native';

import { TextField } from '@/components/ui/text-field';
import { UnderlineButton } from '@/components/ui/underline-button';
import colors from '@/theme/colors';

import { sendCode, verifyCode } from '../hooks/use-email-auth';
import {
  isEmailLike,
  normalizeOtpInput,
  OTP_LENGTH,
  resendWaitSeconds,
  type OtpFlow,
  type SendResult,
  type VerifyResult,
} from '../logic/email-otp';

type Props = {
  flow: OtpFlow;
  /** コードを送る前に確かめること（ログインの前の在庫の確認）。false なら送らない */
  confirmBeforeSend?: () => Promise<boolean>;
  /** コードを確かめられたとき */
  onVerified?: () => void;
};

const NETWORK_MESSAGE = '通信できるところで、もう一度試してください';

function sendMessage(flow: OtpFlow, result: SendResult, email: string) {
  switch (result) {
    case 'sent':
      // ログインでは、未登録のアドレスでも同じ文にする（登録済みかどうかを漏らさない）
      return flow === 'login'
        ? `登録済みのアドレスなら、${email} に確認コードを送りました。届いた${OTP_LENGTH}桁のコードを入力してください`
        : `${email} に確認コードを送りました。届いた${OTP_LENGTH}桁のコードを入力してください`;
    case 'rateLimited':
      return 'コードを送ったばかりです。届いたコードを入力するか、少し待ってから送り直してください';
    case 'invalidEmail':
      return 'メールアドレスを確かめてください';
    case 'network':
      return NETWORK_MESSAGE;
    default:
      return 'いまはコードを送れません。少し待ってから、もう一度試してください';
  }
}

function verifyMessage(result: VerifyResult) {
  switch (result) {
    case 'invalidCode':
      return 'コードが違うか、期限（10分）が切れています。確かめるか、送り直してください';
    case 'rateLimited':
      return '入力の回数が多すぎます。少し待ってから、もう一度試してください';
    case 'network':
      return NETWORK_MESSAGE;
    default:
      return 'いまは確かめられません。少し待ってから、もう一度試してください';
  }
}

/**
 * アドレスの入力 → 6桁の確認コードの入力・再送（docs/screens.md の「メールアドレスの登録」「メールアドレスでログイン」）。
 * 登録とログインで同じ部品を使い、Supabase の呼び出しだけを flow で変える
 */
export function EmailOtpForm({ flow, confirmBeforeSend, onVerified }: Props) {
  const router = useRouter();
  const [step, setStep] = useState<'email' | 'code'>('email');
  const [email, setEmail] = useState('');
  const [code, setCode] = useState('');
  const [message, setMessage] = useState<string>();
  const [error, setError] = useState<string>();
  const [sending, setSending] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [sentAt, setSentAt] = useState<number>();
  const [now, setNow] = useState(() => Date.now());
  // 送っている・確かめている間の2回目の押下を止める。state は描き直すまで変わらないので ref で持つ
  const busy = useRef(false);

  const wait = resendWaitSeconds(sentAt, now);
  useEffect(() => {
    if (wait <= 0) return;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [wait]);

  /** resend: 送り直しのとき。送る前の確認（在庫）は最初の1回だけにする */
  const send = async (resend = false) => {
    if (busy.current) return;
    const address = email.trim();
    if (!isEmailLike(address)) {
      setError('メールアドレスを確かめてください');
      return;
    }
    // 確認の Alert を開く前に止める。止めないと、素早く2回押したときに確認が2つ開く
    busy.current = true;
    if (!resend && confirmBeforeSend && !(await confirmBeforeSend())) {
      busy.current = false;
      return;
    }
    setSending(true);
    setError(undefined);
    try {
      const result = await sendCode(flow, address);
      if (result === 'emailExists') {
        Alert.alert(
          'このアドレスは登録済みです',
          'このアドレスのアカウントを使うときは、ログインしてください',
          [
            { text: 'キャンセル', style: 'cancel' },
            { text: 'ログインする', onPress: () => router.push('/login') },
          ],
        );
        return;
      }
      // 送ったばかり（60秒以内）のときも、前に送ったコードが使えるので、コードの入力へ進む
      if (result === 'sent' || result === 'rateLimited') {
        const sentNow = Date.now();
        // 再送が制限されたときは、送った時刻が分からないので、ここから60秒待ってもらう
        setSentAt(sentNow);
        setNow(sentNow);
        setCode('');
        setStep('code');
        setMessage(sendMessage(flow, result, address));
        return;
      }
      setError(sendMessage(flow, result, address));
    } finally {
      busy.current = false;
      setSending(false);
    }
  };

  const verify = async (token: string) => {
    if (busy.current || token.length !== OTP_LENGTH) return;
    busy.current = true;
    setVerifying(true);
    setError(undefined);
    try {
      const result = await verifyCode(flow, email, token);
      if (result === 'verified') {
        onVerified?.();
        return;
      }
      setError(verifyMessage(result));
      if (result === 'invalidCode') setCode('');
    } finally {
      busy.current = false;
      setVerifying(false);
    }
  };

  const changeCode = (text: string) => {
    const next = normalizeOtpInput(text);
    setCode(next);
    setError(undefined);
    // 自動入力・貼り付けで6桁がそろったら、そのまま確かめる
    if (next.length === OTP_LENGTH) void verify(next);
  };

  if (step === 'email') {
    return (
      <View className="gap-6">
        <TextField
          label="メールアドレス"
          value={email}
          onChangeText={(text) => {
            setEmail(text);
            setError(undefined);
          }}
          placeholder="tea@example.com"
          keyboardType="email-address"
          autoCapitalize="none"
          autoCorrect={false}
          autoComplete="email"
          textContentType="emailAddress"
          returnKeyType="send"
          onSubmitEditing={() => void send()}
          error={error}
        />
        <View className="flex-row justify-end">
          <UnderlineButton
            title="確認コードを送る ›"
            onPress={() => void send()}
            isLoading={sending}
          />
        </View>
      </View>
    );
  }

  return (
    <View className="gap-6">
      {message && <Text className="font-mincho text-body text-ink">{message}</Text>}
      <View className="gap-1">
        <Text className="font-mincho text-caption text-ink/60">確認コード（{OTP_LENGTH}桁）</Text>
        <TextInput
          value={code}
          onChangeText={changeCode}
          // 貼り付けた「123 456」を切らずに受け取るため、maxLength は付けずに normalizeOtpInput で切る
          keyboardType="number-pad"
          // iOS はメール・SMS のコードを、Android は SMS のコードをキーボードの上に出す
          textContentType="oneTimeCode"
          autoComplete={Platform.OS === 'android' ? 'sms-otp' : 'one-time-code'}
          autoFocus
          editable={!verifying}
          placeholder={'0'.repeat(OTP_LENGTH)}
          placeholderTextColor={colors.line}
          accessibilityLabel="確認コード"
          accessibilityHint={error}
          className="border-b border-ink py-2 text-center font-mincho text-display text-ink outline-none"
          style={{ letterSpacing: 12 }}
        />
        {error ? (
          <Text
            className="font-mincho text-caption text-red-900"
            accessibilityRole="alert"
            accessibilityLiveRegion="polite"
          >
            ※ {error}
          </Text>
        ) : null}
      </View>
      <View className="flex-row justify-end">
        <UnderlineButton
          title="確かめる ›"
          onPress={() => void verify(code)}
          disabled={code.length !== OTP_LENGTH}
          isLoading={verifying}
        />
      </View>
      <View className="gap-4">
        <UnderlineButton
          title={wait > 0 ? `コードを送り直す（あと${wait}秒）` : 'コードを送り直す'}
          onPress={() => void send(true)}
          disabled={wait > 0 || verifying}
          isLoading={sending}
        />
        <UnderlineButton
          title="アドレスを入れ直す"
          onPress={() => {
            setStep('email');
            setCode('');
            setError(undefined);
          }}
          disabled={sending || verifying}
        />
      </View>
    </View>
  );
}
