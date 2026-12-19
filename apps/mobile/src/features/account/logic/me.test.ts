import { toMe } from './me';

describe('toMe', () => {
  it('has_preferences が false なら、好みが未登録にする', () => {
    expect(toMe({ id: 'user-1', has_preferences: false })).toEqual({ hasPreferences: false });
  });

  it('has_preferences が true なら、好みが登録済みにする', () => {
    expect(toMe({ id: 'user-1', has_preferences: true })).toEqual({ hasPreferences: true });
  });

  it('has_preferences が返らない（いまの暫定の応答）なら、好みが登録済みとして扱う', () => {
    expect(toMe({ id: 'user-1' })).toEqual({ hasPreferences: true });
  });
});
