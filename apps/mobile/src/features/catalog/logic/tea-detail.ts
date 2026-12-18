// 茶葉の詳細の画面に出す値を、GET /v1/teas/{tea_id} と GET /v1/lots の応答から作る。
// logic/ は API の型を import しないので、使う項目だけの型をここで書く

/** GET /v1/teas/{tea_id} の応答のうち、詳細が使う項目 */
export type TeaForDetail = {
  id: string;
  name: string;
  maker: string | null;
  origin_country: string | null;
  origin_region: string | null;
  flavor_name: string | null;
};

/** GET /v1/lots の1件のうち、詳細が使う項目 */
export type LotForDetail = {
  tea_id: string;
  form: string;
  remaining_g: number | null;
  grams_per_cup: number | null;
  remaining_cups: number | null;
  remaining_count: number | null;
  opened_on: string | null;
  container: string | null;
  finished: boolean;
};

export type TasteLevel = 1 | 2 | 3;

export type TeaStock = {
  form: 'leaf' | 'teabag';
  /** リーフは残り杯数、ティーバッグは残り個数 */
  remainingCount: number;
  /** リーフだけ */
  remainingGrams: number | null;
  gramsPerCup: number | null;
  openedOn: string | null;
  container: string | null;
};

export type TeaDetail = {
  id: string;
  name: string;
  maker: string | null;
  origin: string | null;
  flavor: string | null;
  aroma: string | null;
  body: TasteLevel | null;
  astringency: TasteLevel | null;
  sweetness: TasteLevel | null;
  /** 星評価（0〜3）。まだなら 0 */
  rating: number;
  /** 自分の在庫。なければ null */
  stock: TeaStock | null;
};

export function toTeaDetail(tea: TeaForDetail, lots: LotForDetail[]): TeaDetail {
  // 同じ茶葉の在庫が複数あるときは、一覧の並びで最初の、使い切っていないものを出す
  const lot = lots.find((l) => l.tea_id === tea.id && !l.finished);
  return {
    id: tea.id,
    name: tea.name,
    maker: tea.maker,
    origin: [tea.origin_country, tea.origin_region].filter(Boolean).join(' ') || null,
    flavor: tea.flavor_name,
    // TODO: 香り・コク・渋み・甘みは teas に足す PR（#112 で合意）、星評価は #40 の API ができたら入れる
    aroma: null,
    body: null,
    astringency: null,
    sweetness: null,
    rating: 0,
    stock: lot ? toStock(lot) : null,
  };
}

function toStock(lot: LotForDetail): TeaStock {
  const leaf = lot.form === 'leaf';
  return {
    form: leaf ? 'leaf' : 'teabag',
    remainingCount: (leaf ? lot.remaining_cups : lot.remaining_count) ?? 0,
    remainingGrams: leaf ? lot.remaining_g : null,
    gramsPerCup: leaf ? lot.grams_per_cup : null,
    openedOn: lot.opened_on,
    container: lot.container,
  };
}
