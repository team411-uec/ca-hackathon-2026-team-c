import type { RequestHandler } from 'msw';

import { http } from '../http';
import { findMockTea, mockTeas } from '../teas';

// inventory の偽の応答。淹れる・取り消しでの増減は持たず、形だけを返す。
// ただし POST /v1/lots で足した在庫と、PATCH /v1/lots/{lot_id} での変更は覚えていて、GET /v1/lots に出す
// （登録 → 詳細で見る、編集 → 一覧で見る、を偽の API でも確かめられるように）

const tips = [
  '緑茶・烏龍茶・紅茶は\nすべて同じ植物から作られる',
  'ミルクティーには、コクの強いアッサムが合う',
  'お湯は沸かしたてを使うと、茶葉がよく開く',
];
const randomTip = (n: number) => ({ id: `tip-${n}`, body: tips[n % tips.length] });

let count = 0;
let tipCalls = 0;
const canceled = new Set<string>();

type MockLot = {
  id: string;
  tea_id: string;
  tea_name: string;
  form: string;
  total_g: number | null;
  remaining_g: number | null;
  grams_per_cup: number | null;
  remaining_cups: number | null;
  total_count: number | null;
  remaining_count: number | null;
  container: string | null;
  purchased_on: string | null;
  opened_on: string | null;
  finished: boolean;
  created_at: string;
  expected_empty_on: null;
  deterioration_warning: null;
};
/** POST /v1/lots で足した在庫 */
const createdLots: MockLot[] = [];
/** PATCH /v1/lots/{lot_id} で変えた項目（在庫の id ごと） */
const patches = new Map<string, Partial<MockLot>>();

/** 最初からある在庫（自分で作った茶葉には、最初は在庫がない。足した分だけ出る） */
function baseLots(): MockLot[] {
  return mockTeas
    .filter((tea) => !tea.ownerUserId)
    .map((tea, i): MockLot => {
      const leaf = tea.form === 'leaf';
      return {
        id: `lot-${i + 1}`,
        tea_id: tea.id,
        tea_name: tea.name,
        form: tea.form,
        total_g: leaf ? 100 : null,
        remaining_g: leaf ? 36 : null,
        grams_per_cup: leaf ? 3 : null,
        remaining_cups: leaf ? 12 : null,
        total_count: leaf ? null : 20,
        remaining_count: leaf ? null : 12,
        container: leaf ? 'can' : 'box',
        purchased_on: null,
        opened_on: '2026-12-01',
        finished: false,
        created_at: '2026-12-01T00:00:00+09:00',
        expected_empty_on: null,
        deterioration_warning: null,
      };
    });
}

/** 変更を重ねた、いまの在庫（飲み切ったものは出さない） */
function currentLots(): MockLot[] {
  return [...baseLots(), ...createdLots]
    .map((lot) => ({ ...lot, ...patches.get(lot.id) }))
    .filter((lot) => !lot.finished);
}

export const inventoryHandlers: RequestHandler[] = [
  http.get('/v1/lots', ({ response }) => response(200).json(currentLots())),

  http.patch('/v1/lots/{lot_id}', async ({ params, request, response }) => {
    const lot = currentLots().find((entry) => entry.id === params.lot_id);
    if (!lot) return response.untyped(new Response(null, { status: 404 }));
    const body = await request.json();
    // 送った項目だけを変える（送らなかった項目は変えない）。container・opened_on は null で未設定に戻る
    const next: MockLot = { ...lot };
    if (body.count != null) next.remaining_count = body.count;
    if (body.container !== undefined) next.container = body.container;
    if (body.opened_on !== undefined) next.opened_on = body.opened_on;
    if (body.grams_per_cup != null) next.grams_per_cup = Number(body.grams_per_cup);
    if (body.remaining_ratio != null && next.total_g != null) {
      next.remaining_g = next.total_g * Number(body.remaining_ratio);
    }
    if (body.finished) next.finished = true;
    // リーフは、残りの量か1杯分の使用量が変わったら、残り杯数を計算し直す
    if (next.form === 'leaf' && next.remaining_g != null && next.grams_per_cup) {
      next.remaining_cups = Math.floor(next.remaining_g / next.grams_per_cup);
    }
    patches.set(lot.id, next);
    return response(200).json(next);
  }),

  http.post('/v1/lots', async ({ request, response }) => {
    const body = await request.json();
    const tea = findMockTea(body.tea_id);
    if (!tea) return response.untyped(new Response(null, { status: 404 }));
    const leaf = tea.form === 'leaf';
    // 形状と合わない入力は 422（本物と同じ。本物の業務上の 422 は detail が文字列）
    const leafFields = [body.total_g, body.remaining_ratio, body.grams_per_cup];
    const invalid = leaf
      ? body.count != null || leafFields.some((v) => v == null)
      : leafFields.some((v) => v != null) || body.count == null;
    if (invalid)
      return response.untyped(
        new Response(
          JSON.stringify({ detail: '形態に必要な値が欠けているか、形態と合わない値があります' }),
          {
            status: 422,
            headers: { 'content-type': 'application/json' },
          },
        ),
      );
    count += 1;
    const totalG = leaf ? Number(body.total_g) : null;
    const remainingG = leaf ? Number(body.total_g) * Number(body.remaining_ratio) : null;
    const lot: MockLot = {
      id: `lot-created-${count}`,
      tea_id: tea.id,
      tea_name: tea.name,
      form: tea.form,
      total_g: totalG,
      remaining_g: remainingG,
      grams_per_cup: leaf ? Number(body.grams_per_cup) : null,
      remaining_cups: leaf ? Math.floor((remainingG as number) / Number(body.grams_per_cup)) : null,
      total_count: leaf ? null : (body.count ?? null),
      remaining_count: leaf ? null : (body.count ?? null),
      container: body.container ?? null,
      purchased_on: body.purchased_on ?? null,
      opened_on: body.opened_on ?? null,
      finished: false,
      created_at: new Date().toISOString(),
      expected_empty_on: null,
      deterioration_warning: null,
    };
    createdLots.push(lot);
    return response(201).json(lot);
  }),

  http.post('/v1/teas/{tea_id}/brews', async ({ params, request, response }) => {
    const { cups } = await request.json();
    const tea = findMockTea(params.tea_id);
    if (!tea) return response.untyped(new Response(null, { status: 404 }));
    const leaf = tea.form === 'leaf';
    count += 1;
    return response(201).json({
      brew: {
        id: `brew-${count}`,
        tea_id: params.tea_id,
        cups,
        brewed_at: new Date().toISOString(),
        consumed_g: leaf ? 3 * cups : null,
        consumed_count: leaf ? null : cups,
      },
      lots: [],
      brew_time_sec: tea.brewTimeSec,
      tea: {
        id: params.tea_id,
        name: tea.name,
        maker: tea.maker,
        form: tea.form,
        flavor_name: tea.flavorName,
        origin_country: tea.originCountry,
        origin_region: null,
        description: null,
      },
      tip: randomTip(count),
    });
  }),

  http.get('/v1/tips/random', ({ response }) => {
    tipCalls += 1;
    // 4回に1回は 404（承認済みの Tips が1件もない）にして、入れ替えの失敗の表示を確かめられるようにする
    if (tipCalls % 4 === 0) return response.untyped(new Response(null, { status: 404 }));
    count += 1;
    return response(200).json(randomTip(count));
  }),

  http.delete('/v1/brews/{brew_id}', ({ params, response }) => {
    // 取り消し済みは 409（docs/api.md）。openapi.json に 409 がまだないので、型を外して返す
    if (canceled.has(params.brew_id)) return response.untyped(new Response(null, { status: 409 }));
    canceled.add(params.brew_id);
    return response(200).json({
      brew_id: params.brew_id,
      canceled_at: new Date().toISOString(),
      lots: [],
    });
  }),
];
