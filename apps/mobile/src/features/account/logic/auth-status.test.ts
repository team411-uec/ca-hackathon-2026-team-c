import { resolveAuthStatus } from './auth-status';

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
