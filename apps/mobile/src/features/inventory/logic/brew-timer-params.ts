/** POST /v1/teas/{tea_id}/brews の応答のうち、タイマーが使う項目（logic/ は API の型を import しないので、ここで書く） */
export type BrewForTimer = {
  brew: { id: string };
  brew_time_sec: number | null;
  tea: {
    id: string;
    name: string;
    origin_country: string | null;
    flavor_name: string | null;
  };
  tip: { body: string } | null;
};

/** 抽出タイマーの画面（/timer）に渡す値。ルートの値は文字列しか渡せないので、秒数も文字列にする */
export type TimerParams = {
  brewId: string;
  teaId: string;
  teaName: string;
  steepSeconds: string;
  teaSummary: string;
  tip: string;
};

/** 自分用メモにも茶葉にも蒸らし時間がないときの秒数 */
export const DEFAULT_STEEP_SECONDS = 180;

/**
 * 淹れた応答を、タイマーに渡す値にする。
 * 蒸らし時間は、一覧で変えた秒数 → 応答の秒数（自分用メモ → 茶葉の推奨）→ 既定の秒数 の順に使う
 */
export function toTimerParams(response: BrewForTimer, steepSeconds?: number): TimerParams {
  const { tea } = response;
  return {
    brewId: response.brew.id,
    teaId: tea.id,
    teaName: tea.name,
    steepSeconds: String(steepSeconds ?? response.brew_time_sec ?? DEFAULT_STEEP_SECONDS),
    teaSummary: [tea.name, tea.origin_country, tea.flavor_name].filter(Boolean).join('　'),
    tip: response.tip?.body ?? '',
  };
}
