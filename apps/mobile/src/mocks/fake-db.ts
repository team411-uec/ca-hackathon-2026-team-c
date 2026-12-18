// 茶葉の詳細の画面（#45）を GET /v1/teas/{tea_id} につなぐまで、画面を動かすための偽のデータ。
// 淹れる・取り消しは API につないだので、偽の応答は src/mocks/handlers/inventory.ts にある。
// 各 feature の hooks だけが使う。API が入ったら hooks を $api に置き換えて、このファイルを消す。
// 型は docs/api.md の説明から決めた仮のもの。本物の応答の形が決まったら合わせる。

export type FakeContainer = 'can' | 'zip_bag' | 'clip_bag' | 'box' | 'sachet';
export type TeaForm = 'leaf' | 'teabag';
export type TasteLevel = 1 | 2 | 3;

/** GET /lots の1件（仮） */
export type LotSummary = {
  id: string;
  teaId: string;
  teaName: string;
  form: TeaForm;
  /** リーフは残り杯数、ティーバッグは残り個数 */
  remainingCount: number;
  /** リーフだけ */
  remainingGrams: number | null;
  gramsPerCup: number | null;
  openedOn: string | null;
  container: FakeContainer | null;
  isStale: boolean;
  /** 蒸らし時間（自分で直した値があればそれ） */
  steepSeconds: number;
};

/** GET /teas/{tea_id} の応答（仮） */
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
  stock: LotSummary | null;
};

type Tea = Omit<TeaDetail, 'stock' | 'rating'> & { form: TeaForm; steepSeconds: number };
type Lot = {
  id: string;
  teaId: string;
  remaining: number;
  gramsPerCup: number | null;
  openedOn: string | null;
  container: FakeContainer | null;
  isStale: boolean;
};

const teas: Tea[] = [
  {
    id: 'tea-earl-grey',
    name: 'アールグレイ',
    maker: 'トワイニング',
    origin: 'スリランカ',
    flavor: 'ベルガモット',
    aroma: '花・果実',
    body: 2,
    astringency: 1,
    sweetness: 2,
    form: 'leaf',
    steepSeconds: 180,
  },
  {
    id: 'tea-darjeeling',
    name: 'ダージリン',
    maker: null,
    origin: 'インド',
    flavor: 'マスカテル',
    aroma: '花・果実',
    body: 1,
    astringency: 2,
    sweetness: 1,
    form: 'leaf',
    steepSeconds: 150,
  },
  {
    id: 'tea-assam',
    name: 'アッサム',
    maker: '日東紅茶',
    origin: 'インド',
    flavor: null,
    aroma: 'モルト',
    body: 3,
    astringency: 2,
    sweetness: 2,
    form: 'teabag',
    steepSeconds: 120,
  },
];

const lots: Lot[] = [
  {
    id: 'lot-1',
    teaId: 'tea-earl-grey',
    remaining: 21,
    gramsPerCup: 3,
    openedOn: '2026-12-01',
    container: 'can',
    isStale: false,
  },
  {
    id: 'lot-2',
    teaId: 'tea-darjeeling',
    remaining: 9,
    gramsPerCup: 3,
    openedOn: '2026-09-01',
    container: 'clip_bag',
    isStale: true,
  },
  {
    id: 'lot-3',
    teaId: 'tea-assam',
    remaining: 12,
    gramsPerCup: null,
    openedOn: null,
    container: 'box',
    isStale: false,
  },
];

const ratings = new Map<string, number>([['tea-earl-grey', 2]]);

/** 通信している感じを出すための待ち */
const wait = (ms = 300) => new Promise((resolve) => setTimeout(resolve, ms));

function findTea(teaId: string): Tea {
  const tea = teas.find((t) => t.id === teaId);
  if (!tea) throw new Error(`茶葉が見つからない: ${teaId}`);
  return tea;
}

function toSummary(lot: Lot): LotSummary {
  const tea = findTea(lot.teaId);
  const leaf = tea.form === 'leaf' && lot.gramsPerCup !== null;
  return {
    id: lot.id,
    teaId: tea.id,
    teaName: tea.name,
    form: tea.form,
    remainingCount: leaf ? Math.floor(lot.remaining / lot.gramsPerCup!) : lot.remaining,
    remainingGrams: leaf ? lot.remaining : null,
    gramsPerCup: lot.gramsPerCup,
    openedOn: lot.openedOn,
    container: lot.container,
    isStale: lot.isStale,
    steepSeconds: tea.steepSeconds,
  };
}

/** GET /teas/{tea_id} */
export async function getTea(teaId: string): Promise<TeaDetail> {
  await wait();
  const { form: _form, steepSeconds: _steep, ...tea } = findTea(teaId);
  const lot = lots.find((l) => l.teaId === teaId && l.remaining > 0);
  return { ...tea, rating: ratings.get(teaId) ?? 0, stock: lot ? toSummary(lot) : null };
}
