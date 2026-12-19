// 好みの入力（docs/spec.md の「好みの登録」）。好きな香り（8種類から複数）と、コク・渋み・甘み（各1〜3）

export type PreferenceLevel = 1 | 2 | 3;

/** 好きな香りの選択肢のキー（docs/api.md の PUT /me/preferences の8種類）。表示の名前と色は aroma-selector が持つ */
export type AromaKey =
  | 'floral'
  | 'fruity'
  | 'honey'
  | 'green'
  | 'roasty'
  | 'smoky'
  | 'spicy'
  | 'woody';

export type PreferencesDraft = {
  /** 好きな香り。空でもよい（docs/api.md の PUT /me/preferences） */
  aromas: AromaKey[];
  /** まだ選んでいなければ null */
  body: PreferenceLevel | null;
  astringency: PreferenceLevel | null;
  sweetness: PreferenceLevel | null;
};

export const EMPTY_PREFERENCES: PreferencesDraft = {
  aromas: [],
  body: null,
  astringency: null,
  sweetness: null,
};

/** 味の好み3つを選んでいれば保存できる。香りは空でもよい */
export function canSavePreferences(draft: PreferencesDraft): boolean {
  return draft.body !== null && draft.astringency !== null && draft.sweetness !== null;
}
