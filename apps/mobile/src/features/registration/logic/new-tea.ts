// 手入力で新しい茶葉を作るときの入力欄と、POST /v1/teas の本文への変換（docs/screens.md の「手入力で新しい茶葉」）。
// logic/ は @/api を import できないので、本文の型は使う項目だけを手で書く

export type TeaFormKind = 'leaf' | 'teabag';
export type TasteLevel = 1 | 2 | 3;

/** 入力欄の値。文字の欄は未入力を空文字で持つ */
export type ManualTeaForm = {
  name: string;
  form: TeaFormKind | null;
  maker: string;
  originCountry: string;
  flavorName: string;
  body: TasteLevel | null;
  astringency: TasteLevel | null;
  sweetness: TasteLevel | null;
};

export const emptyManualTea: ManualTeaForm = {
  name: '',
  form: null,
  maker: '',
  originCountry: '',
  flavorName: '',
  body: null,
  astringency: null,
  sweetness: null,
};

/** POST /v1/teas の本文のうち、この画面で送る項目 */
export type NewTeaBody = {
  name: string;
  form: TeaFormKind;
  maker?: string;
  origin_country?: string;
  flavor_name?: string;
  body?: TasteLevel;
  astringency?: TasteLevel;
  sweetness?: TasteLevel;
};

export type ManualTeaErrors = { name?: string; form?: string };

/** 必須の2項目（名前・形状）の誤りを返す。なければ空のオブジェクト */
export function validateManualTea(input: ManualTeaForm): ManualTeaErrors {
  const errors: ManualTeaErrors = {};
  if (input.name.trim() === '') errors.name = '茶葉の名称を入力してください';
  if (input.form === null) errors.form = 'リーフかティーバッグかを選んでください';
  return errors;
}

/** 入力欄を、API に送る本文にする。空の任意項目は入れない（API は未指定を null として扱う） */
export function toNewTeaRequest(input: ManualTeaForm): NewTeaBody {
  if (input.form === null) throw new Error('form が未選択のまま本文にはできない');
  const body: NewTeaBody = { name: input.name.trim(), form: input.form };
  const maker = input.maker.trim();
  const origin = input.originCountry.trim();
  const flavor = input.flavorName.trim();
  if (maker) body.maker = maker;
  if (origin) body.origin_country = origin;
  if (flavor) body.flavor_name = flavor;
  if (input.body) body.body = input.body;
  if (input.astringency) body.astringency = input.astringency;
  if (input.sweetness) body.sweetness = input.sweetness;
  return body;
}
