import {
  isEmailLike,
  normalizeOtpInput,
  OTP_LENGTH,
  RESEND_INTERVAL_SECONDS,
  resendWaitSeconds,
  toSendResult,
  toVerifyResult,
} from './email-otp';

describe('normalizeOtpInput', () => {
  it('数字だけを残す', () => {
    expect(normalizeOtpInput('12a3')).toBe('123');
  });

  it('貼り付けたコードの空白やハイフンを除く', () => {
    expect(normalizeOtpInput(' 123 456 ')).toBe('123456');
    expect(normalizeOtpInput('123-456')).toBe('123456');
  });

  it('全角の数字は半角にする', () => {
    expect(normalizeOtpInput('１２３４５６')).toBe('123456');
  });

  it('6桁より長ければ、先頭の6桁にする', () => {
    expect(normalizeOtpInput('12345678')).toBe('123456');
    expect(OTP_LENGTH).toBe(6);
  });

  it('空なら空のまま', () => {
    expect(normalizeOtpInput('')).toBe('');
  });
});

describe('isEmailLike', () => {
  it('@ の前後に文字があり、ドメインにドットがあればアドレスとみなす', () => {
    expect(isEmailLike('tea@example.com')).toBe(true);
  });

  it('前後の空白は無視する', () => {
    expect(isEmailLike('  tea@example.com ')).toBe(true);
  });

  it.each(['', 'tea', 'tea@', '@example.com', 'tea@example', 'te a@example.com'])(
    '%p はアドレスとみなさない',
    (value) => {
      expect(isEmailLike(value)).toBe(false);
    },
  );
});

describe('toSendResult', () => {
  it('エラーがなければ送れた', () => {
    expect(toSendResult('register', null)).toBe('sent');
    expect(toSendResult('login', null)).toBe('sent');
  });

  it('ログインで未登録のアドレス（otp_disabled）は、送れたときと同じに扱う', () => {
    expect(toSendResult('login', { code: 'otp_disabled' })).toBe('sent');
  });

  it('登録で otp_disabled が返ることはないので、失敗にする', () => {
    expect(toSendResult('register', { code: 'otp_disabled' })).toBe('failed');
  });

  it('登録で、ほかの人が登録済みのアドレス（email_exists）なら、ログインを案内する', () => {
    expect(toSendResult('register', { code: 'email_exists' })).toBe('emailExists');
  });

  it('60秒以内の再送（over_email_send_rate_limit）は、待ってもらう', () => {
    expect(toSendResult('register', { code: 'over_email_send_rate_limit' })).toBe('rateLimited');
    expect(toSendResult('login', { code: 'over_email_send_rate_limit' })).toBe('rateLimited');
  });

  it('アドレスの形が正しくなければ、入力を直してもらう', () => {
    expect(toSendResult('login', { code: 'email_address_invalid' })).toBe('invalidEmail');
    expect(toSendResult('register', { code: 'validation_failed' })).toBe('invalidEmail');
  });

  it('通信できなかったら network にする', () => {
    expect(toSendResult('login', { name: 'AuthRetryableFetchError' })).toBe('network');
  });

  it('それ以外は失敗にする', () => {
    expect(toSendResult('login', { code: 'unexpected_failure' })).toBe('failed');
    expect(toSendResult('login', {})).toBe('failed');
  });
});

describe('toVerifyResult', () => {
  it('エラーがなければ確かめられた', () => {
    expect(toVerifyResult(null)).toBe('verified');
  });

  it('コードが違う・期限切れ（otp_expired）なら、コードを確かめてもらう', () => {
    expect(toVerifyResult({ code: 'otp_expired' })).toBe('invalidCode');
  });

  it('入力の回数が多すぎるときは、待ってもらう', () => {
    expect(toVerifyResult({ code: 'over_request_rate_limit' })).toBe('rateLimited');
  });

  it('通信できなかったら network にする', () => {
    expect(toVerifyResult({ name: 'AuthRetryableFetchError' })).toBe('network');
  });

  it('それ以外は失敗にする', () => {
    expect(toVerifyResult({ code: 'unexpected_failure' })).toBe('failed');
  });
});

describe('resendWaitSeconds', () => {
  const sentAt = 1_000_000;

  it('送った直後は60秒待つ', () => {
    expect(RESEND_INTERVAL_SECONDS).toBe(60);
    expect(resendWaitSeconds(sentAt, sentAt)).toBe(60);
  });

  it('端数は切り上げる', () => {
    expect(resendWaitSeconds(sentAt, sentAt + 59_500)).toBe(1);
  });

  it('60秒たったら待たない', () => {
    expect(resendWaitSeconds(sentAt, sentAt + 60_000)).toBe(0);
    expect(resendWaitSeconds(sentAt, sentAt + 120_000)).toBe(0);
  });

  it('まだ送っていなければ待たない', () => {
    expect(resendWaitSeconds(undefined, sentAt)).toBe(0);
  });
});
