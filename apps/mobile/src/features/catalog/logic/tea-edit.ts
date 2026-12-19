// 茶葉情報の編集（docs/spec.md の「茶葉情報の編集」）。
// 項目ごとに「自分用メモ」か「みんなの茶葉情報」かの保存先を選ばせ、変えた項目だけを保存先ごとに分ける

type TasteLevel = 1 | 2 | 3;

/** 編集画面の入力値。文字は空欄を '' で表す */
export type TeaEditValues = {
  name: string;
  maker: string;
  origin: string;
  flavor: string;
  body: TasteLevel | null;
  astringency: TasteLevel | null;
  sweetness: TasteLevel | null;
  /** 口当たり・感想。主観なので、自分用メモにだけ入れる */
  impression: string;
};

export type EditField = keyof TeaEditValues;
/** みんなの茶葉情報に直せる項目（パッケージなどで確かめられる事実だけ） */
export type SharedField = Exclude<EditField, 'impression'>;
export type Destination = 'note' | 'shared';

export const SHARED_FIELDS: SharedField[] = [
  'name',
  'maker',
  'origin',
  'flavor',
  'body',
  'astringency',
  'sweetness',
];

export type SplitEdits = {
  shared: Partial<TeaEditValues>;
  notes: Partial<TeaEditValues>;
};

const normalize = (value: string | TasteLevel | null) =>
  typeof value === 'string' ? value.trim() : value;

/** 変えた項目だけを、選んだ保存先ごとに分ける。選ばなかった項目は自分用メモに入れる */
export function splitEdits(
  original: TeaEditValues,
  draft: TeaEditValues,
  destinations: Partial<Record<SharedField, Destination>>,
): SplitEdits {
  const result: SplitEdits = { shared: {}, notes: {} };
  const fields = Object.keys(original) as EditField[];

  for (const field of fields) {
    const next = normalize(draft[field]);
    if (next === normalize(original[field])) continue;
    const toShared = field !== 'impression' && destinations[field] === 'shared';
    (toShared ? result.shared : result.notes)[field] = next as never;
  }
  return result;
}
