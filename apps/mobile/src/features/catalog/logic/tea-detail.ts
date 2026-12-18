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
  /** リーフは残り杯数、ティーバッグは残り個数。リーフで1杯分の量が分からないときは null */
  remainingCount: number | null;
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
  const own = lots.filter((l) => l.tea_id === tea.id && !l.finished);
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
    stock: own.length > 0 ? toStock(own) : null,
  };
}

/** 同じ茶葉の在庫を1つにまとめる。残りは合計する（docs/spec.md の「同じ茶葉の在庫が複数あるときは、残量を合計して扱う」） */
function toStock(lots: LotForDetail[]): TeaStock {
  // 開封日と容器は、次に減らす在庫のものを出す。淹れるときは開封済みを開封日の古い順に減らす（docs/api.md）
  const opened = lots
    .filter((l) => l.opened_on !== null)
    .sort((a, b) => (a.opened_on! < b.opened_on! ? -1 : 1));
  const next = opened[0] ?? lots[0];
  const leaf = next.form === 'leaf';
  return {
    form: leaf ? 'leaf' : 'teabag',
    remainingCount: sum(lots.map((l) => (leaf ? l.remaining_cups : l.remaining_count))),
    remainingGrams: leaf ? sum(lots.map((l) => l.remaining_g)) : null,
    gramsPerCup: leaf ? next.grams_per_cup : null,
    openedOn: next.opened_on,
    container: next.container,
  };
}

/** 合計する。1つでも分からない値があれば、合計も分からないとして null */
function sum(values: (number | null)[]): number | null {
  if (values.some((v) => v === null)) return null;
  return (values as number[]).reduce((a, b) => a + b, 0);
}
