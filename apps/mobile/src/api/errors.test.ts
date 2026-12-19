import { ApiError, toApiErrorKind } from './errors';

describe('toApiErrorKind', () => {
  it('429 は quota_exceeded にする', () => {
    expect(toApiErrorKind(new ApiError(429, { detail: '今日の上限です' }))).toBe('quota_exceeded');
  });

  it('503 は ai_unavailable にする', () => {
    expect(toApiErrorKind(new ApiError(503, { fallback: 'manual' }))).toBe('ai_unavailable');
  });

  it('detail が配列の 422 は、入力の検証のエラーとして invalid にする', () => {
    const body = { detail: [{ loc: ['body', 'name'], msg: 'Field required', type: 'missing' }] };
    expect(toApiErrorKind(new ApiError(422, body))).toBe('invalid');
  });

  it('detail が配列でない 422 は not_shareable にする', () => {
    expect(toApiErrorKind(new ApiError(422, { detail: '共有では直せない項目です' }))).toBe(
      'not_shareable',
    );
  });

  it('404 は not_found にする', () => {
    expect(toApiErrorKind(new ApiError(404, null))).toBe('not_found');
  });

  it('409 は、今の状態とぶつかったとして conflict にする', () => {
    expect(toApiErrorKind(new ApiError(409, { detail: '在庫が足りません' }))).toBe('conflict');
  });

  it('それ以外のステータスは unknown にする', () => {
    expect(toApiErrorKind(new ApiError(500, null))).toBe('unknown');
  });

  it('fetch が投げた TypeError は、通信できないとして network にする', () => {
    expect(toApiErrorKind(new TypeError('Network request failed'))).toBe('network');
  });

  it('ApiError でも TypeError でもないものは unknown にする', () => {
    expect(toApiErrorKind(new Error('?'))).toBe('unknown');
    expect(toApiErrorKind('?')).toBe('unknown');
  });
});
