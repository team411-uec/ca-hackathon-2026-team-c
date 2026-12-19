import type { RequestHandler } from 'msw';

import { http } from '../http';
import { findMockTea, mockTeas } from '../teas';

// inventory の偽の応答。在庫の増減は持たず、形だけを返す

const tips = [
  '緑茶・烏龍茶・紅茶は\nすべて同じ植物から作られる',
  'ミルクティーには、コクの強いアッサムが合う',
  'お湯は沸かしたてを使うと、茶葉がよく開く',
];
const randomTip = (n: number) => ({ id: `tip-${n}`, body: tips[n % tips.length] });

let count = 0;
let tipCalls = 0;
const canceled = new Set<string>();

export const inventoryHandlers: RequestHandler[] = [
  http.get('/v1/lots', ({ response }) =>
    response(200).json(
      mockTeas.map((tea, i) => {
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
      }),
    ),
  ),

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
