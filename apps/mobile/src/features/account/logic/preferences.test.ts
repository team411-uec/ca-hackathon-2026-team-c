import { canSavePreferences, EMPTY_PREFERENCES, type PreferencesDraft } from './preferences';

describe('canSavePreferences', () => {
  it('何も選んでいなければ、保存できない', () => {
    expect(canSavePreferences(EMPTY_PREFERENCES)).toBe(false);
  });

  it('コク・渋み・甘みの3つを選べば、保存できる', () => {
    const draft: PreferencesDraft = { aromas: [], body: 2, astringency: 1, sweetness: 3 };
    expect(canSavePreferences(draft)).toBe(true);
  });

  it('味が1つでも未選択なら、保存できない', () => {
    expect(
      canSavePreferences({ aromas: ['floral' as const], body: 2, astringency: null, sweetness: 3 }),
    ).toBe(false);
  });

  it('好きな香りは空でも、保存できる（api.md: 空でもよい）', () => {
    expect(canSavePreferences({ aromas: [], body: 1, astringency: 1, sweetness: 1 })).toBe(true);
  });
});
