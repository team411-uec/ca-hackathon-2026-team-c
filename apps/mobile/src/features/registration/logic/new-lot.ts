// 残量の入力で入れた値の検査と、POST /v1/lots の本文への変換（docs/screens.md の「個数・残りの割合の入力」）。
// logic/ は @/api を import できないので、茶葉と本文の型は使う項目だけを手で書く

/** 在庫を足す茶葉のうち、初期値に使う項目（GET /v1/teas/{tea_id} の応答の一部） */
export type TeaForLot = {
  form: string;
  net_weight_g: number | null;
  leaf_g_per_cup: number | null;
  pieces_per_package: number | null;
};

/** ティーバッグの個数の上限。画面の増減の部品と、送る前の検査で同じ値を使う */
export const MAX_COUNT = 9999;

/** 保存容器（inventory_lots.container）。logic/ は inventory を import できないので、同じ値を手で書く */
export type LotContainer = 'can' | 'zip_bag' | 'clip_bag' | 'box' | 'sachet';

/** 入力欄の値。g の欄は、打ちかけの文字を持てるよう文字列で持つ */
export type LotInput = {
  form: 'leaf' | 'teabag';
  /** リーフの内容量（g） */
  totalG: string;
  /** リーフの1杯分の使用量（g） */
  gramsPerCup: string;
  /** リーフの残りの割合（0〜100 の %） */
  remainingPercent: number;
  /** ティーバッグの個数 */
  count: number;
  /** 保存容器。未設定は null */
  container: LotContainer | null;
  /** 開封日（YYYY-MM-DD）。未設定は null */
  openedOn: string | null;
};

export type LotInputErrors = Partial<Record<'totalG' | 'gramsPerCup' | 'count', string>>;

/** POST /v1/lots の本文のうち、この画面で送る項目 */
export type NewLotBody = {
  tea_id: string;
  total_g?: number;
  remaining_ratio?: number;
  grams_per_cup?: number;
  count?: number;
  container?: LotContainer;
  opened_on?: string;
};

/** 茶葉の内容量・推奨の1杯分・入数があれば初期値に入れる。残りの割合は満タン（100%）から始める */
export function initialLotInput(tea: TeaForLot): LotInput {
  return {
    form: tea.form === 'teabag' ? 'teabag' : 'leaf',
    totalG: tea.net_weight_g === null ? '' : String(tea.net_weight_g),
    gramsPerCup: tea.leaf_g_per_cup === null ? '' : String(tea.leaf_g_per_cup),
    remainingPercent: 100,
    count: tea.pieces_per_package ?? 1,
    container: null,
    openedOn: null,
  };
}

/** 正の有限の数になる文字列だけ数にする。それ以外は null（桁が多すぎて無限大になる数も受けない） */
function toPositive(text: string): number | null {
  const trimmed = text.trim();
  if (!/^\d+(\.\d+)?$/.test(trimmed)) return null;
  const value = Number(trimmed);
  return Number.isFinite(value) && value > 0 ? value : null;
}

/** 内容量 × 残りの割合（g）。内容量が正の数でなければ null */
export function remainingGramsPreview(totalG: string, percent: number): number | null {
  const total = toPositive(totalG);
  return total === null ? null : (total * percent) / 100;
}

/** 形状に合う欄だけ見る。リーフは内容量と1杯分、ティーバッグは個数 */
export function validateLotInput(input: LotInput): LotInputErrors {
  const errors: LotInputErrors = {};
  if (input.form === 'leaf') {
    if (toPositive(input.totalG) === null) errors.totalG = '内容量は0より大きい数で入れてください';
    if (toPositive(input.gramsPerCup) === null) {
      errors.gramsPerCup = '1杯分の使用量は0より大きい数で入れてください';
    }
  } else if (!Number.isInteger(input.count) || input.count < 1 || input.count > MAX_COUNT) {
    errors.count = `個数は1以上${MAX_COUNT}以下にしてください`;
  }
  return errors;
}

/** リーフは g の3項目、ティーバッグは個数だけを送る（形状と合わない項目を送ると API が 422 を返す） */
export function toNewLotRequest(teaId: string, input: LotInput): NewLotBody {
  if (Object.keys(validateLotInput(input)).length > 0) {
    throw new Error('入力に誤りがあるまま、在庫の本文に変換できない');
  }
  const body: NewLotBody =
    input.form === 'leaf'
      ? {
          tea_id: teaId,
          total_g: toPositive(input.totalG) as number,
          // 35 / 100 は 0.35 になるが、0.35 を 100 倍して戻すような誤差を出さないよう、割る向きで作る
          remaining_ratio: input.remainingPercent / 100,
          grams_per_cup: toPositive(input.gramsPerCup) as number,
        }
      : { tea_id: teaId, count: input.count };
  if (input.container) body.container = input.container;
  if (input.openedOn) body.opened_on = input.openedOn;
  return body;
}
