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
  /** コク・渋み・甘み（1〜3）。分からなければ null */
  body: number | null;
  astringency: number | null;
  sweetness: number | null;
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
  purchased_on: string | null;
  created_at: string;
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
    // TODO: 香りは teas にまだ列がない。星評価は #40 の API（#130）ができたら入れる
    aroma: null,
    body: toTasteLevel(tea.body),
    astringency: toTasteLevel(tea.astringency),
    sweetness: toTasteLevel(tea.sweetness),
    rating: 0,
    stock: own.length > 0 ? toStock(own) : null,
  };
}

/** 同じ茶葉の在庫を1つにまとめる。残りは合計する（docs/spec.md の「同じ茶葉の在庫が複数あるときは、残量を合計して扱う」）。
 * 開封日と容器は、次に減らす在庫のものを出す */
function toStock(lots: LotForDetail[]): TeaStock {
  const next = nextLot(lots);
  const leaf = next.form === 'leaf';
  const grams = leaf ? sum(lots.map((l) => l.remaining_g)) : null;
  const remainingGrams = grams === null ? null : roundGrams(grams);
  const gramsPerCup = leaf ? next.grams_per_cup : null;
  return {
    form: leaf ? 'leaf' : 'teabag',
    remainingCount: leaf
      ? leafCups(lots, remainingGrams, gramsPerCup)
      : sum(lots.map((l) => l.remaining_count)),
    remainingGrams,
    gramsPerCup,
    openedOn: next.opened_on,
    container: next.container,
  };
}

/**
 * 次に減らす在庫。淹れるときの順（docs/api.md）に合わせる：
 * 開封済みを開封日の古い順に、なければ未開封を購入日（なければ登録日）の古い順に。
 * 残量 0 の在庫からは減らせないので、残量がある在庫を先に選ぶ（バックエンドの brew_planning.py と同じ）
 */
function nextLot(lots: LotForDetail[]): LotForDetail {
  const left = lots.filter((l) => (remaining(l) ?? 0) > 0);
  return byBrewOrder(left.length > 0 ? left : lots);
}

/** 在庫の残量。リーフはグラム、ティーバッグは個数 */
function remaining(lot: LotForDetail): number | null {
  return lot.form === 'leaf' ? lot.remaining_g : lot.remaining_count;
}

function byBrewOrder(lots: LotForDetail[]): LotForDetail {
  const opened = lots.filter((l) => l.opened_on !== null);
  if (opened.length > 0) return oldest(opened, (l) => l.opened_on!);
  return oldest(lots, (l) => l.purchased_on ?? l.created_at);
}

function oldest(lots: LotForDetail[], key: (lot: LotForDetail) => string): LotForDetail {
  return lots.reduce((a, b) => (key(b) < key(a) ? b : a));
}

/**
 * リーフの残り杯数。どの在庫も杯数が分かれば合計する。
 * 1杯分の量が分からない在庫が混ざっていれば、グラムの合計を次に減らす在庫の1杯分の量で割る
 */
function leafCups(
  lots: LotForDetail[],
  remainingGrams: number | null,
  gramsPerCup: number | null,
): number | null {
  const cups = sum(lots.map((l) => l.remaining_cups));
  if (cups !== null) return cups;
  if (remainingGrams === null || !gramsPerCup) return null;
  return Math.floor(remainingGrams / gramsPerCup);
}

/** 合計する。1つでも分からない値があれば、合計も分からないとして null */
function sum(values: (number | null)[]): number | null {
  if (values.some((v) => v === null)) return null;
  return (values as number[]).reduce((a, b) => a + b, 0);
}

/** グラムの合計に出る小数の誤差（0.1 + 0.2 = 0.30000000000000004 など）を、0.01g 単位に丸めて消す */
function roundGrams(grams: number): number {
  return Math.round(grams * 100) / 100;
}

function toTasteLevel(value: number | null): TasteLevel | null {
  return value === 1 || value === 2 || value === 3 ? value : null;
}
