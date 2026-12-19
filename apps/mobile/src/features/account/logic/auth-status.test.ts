import {
  hasUserChanged,
  resolveAccount,
  resolveAuthStatus,
  shouldWarnGuestStockLoss,
} from './auth-status';

describe('resolveAuthStatus', () => {
  it('セッションがなければ loading にする', () => {
    expect(resolveAuthStatus({ hasSession: false, me: undefined })).toBe('loading');
  });

  it('セッションがあっても、GET /me の結果がまだなければ loading にする', () => {
    expect(resolveAuthStatus({ hasSession: true, me: undefined })).toBe('loading');
  });

  it('好みが未登録なら needsPreferences にする', () => {
    expect(resolveAuthStatus({ hasSession: true, me: { hasPreferences: false } })).toBe(
      'needsPreferences',
    );
  });

  it('好みが登録済みなら ready にする', () => {
    expect(resolveAuthStatus({ hasSession: true, me: { hasPreferences: true } })).toBe('ready');
  });

  it('ログアウトしてセッションがなくなったら、前の GET /me の結果が残っていても loading にする', () => {
    expect(resolveAuthStatus({ hasSession: false, me: { hasPreferences: true } })).toBe('loading');
  });
});

describe('hasUserChanged', () => {
  it('起動して最初のセッションが来たら、変わったとみなす', () => {
    expect(hasUserChanged(undefined, 'a')).toBe(true);
  });

  it('メールアドレスの登録やトークンの更新で同じユーザーのままなら、変わっていない', () => {
    expect(hasUserChanged('a', 'a')).toBe(false);
  });

  it('別のアカウントでログインしたら、変わった', () => {
    expect(hasUserChanged('a', 'b')).toBe(true);
  });

  it('ログアウトしてセッションがなくなったら、変わった', () => {
    expect(hasUserChanged('a', undefined)).toBe(true);
  });

  it('セッションがないまま、もう一度通知が来ても、変わっていない', () => {
    expect(hasUserChanged(undefined, undefined)).toBe(false);
  });
});

describe('resolveAccount', () => {
  it('セッションがなければゲストにする', () => {
    expect(resolveAccount(undefined)).toEqual({ kind: 'guest' });
  });

  it('匿名ログインのユーザーはゲストにする', () => {
    expect(resolveAccount({ is_anonymous: true, email: undefined })).toEqual({ kind: 'guest' });
  });

  it('登録のコードを送っただけ（確かめる前）なら、まだゲストにする', () => {
    // updateUser({ email }) のあと、確かめるまでは new_email にだけ入り、is_anonymous は true のまま
    expect(resolveAccount({ is_anonymous: true, email: '' })).toEqual({ kind: 'guest' });
  });

  it('コードを確かめたユーザーは登録済みにし、アドレスを持つ', () => {
    expect(resolveAccount({ is_anonymous: false, email: 'tea@example.com' })).toEqual({
      kind: 'registered',
      email: 'tea@example.com',
    });
  });

  it('匿名でなくてもアドレスがなければ、ログアウトさせないようゲストにする', () => {
    expect(resolveAccount({ is_anonymous: false, email: undefined })).toEqual({ kind: 'guest' });
  });
});

describe('shouldWarnGuestStockLoss', () => {
  it('ゲストで在庫があれば、引き継がれないことを確認する', () => {
    expect(shouldWarnGuestStockLoss({ kind: 'guest' }, 2)).toBe(true);
  });

  it('ゲストで在庫がなければ確認しない', () => {
    expect(shouldWarnGuestStockLoss({ kind: 'guest' }, 0)).toBe(false);
  });

  it('ゲストで在庫の数が分からない（読み込み中・失敗）ときは、念のため確認する', () => {
    expect(shouldWarnGuestStockLoss({ kind: 'guest' }, undefined)).toBe(true);
  });

  it('登録済みなら、在庫はそのアカウントに残るので確認しない', () => {
    expect(shouldWarnGuestStockLoss({ kind: 'registered', email: 'tea@example.com' }, 3)).toBe(
      false,
    );
  });
});
