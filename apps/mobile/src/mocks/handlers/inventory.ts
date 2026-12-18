import type { RequestHandler } from 'msw';

import { http } from '../http';

// inventory の偽の応答。在庫の増減は持たず、淹れる・取り消しの形だけを返す

const teas: Record<string, { name: string; origin: string; flavor: string | null; sec: number }> = {
  'tea-earl-grey': { name: 'アールグレイ', origin: 'スリランカ', flavor: 'ベルガモット', sec: 180 },
  'tea-darjeeling': { name: 'ダージリン', origin: 'インド', flavor: null, sec: 210 },
  'tea-assam': { name: 'アッサム', origin: 'インド', flavor: null, sec: 240 },
};

const tips = [
  '緑茶・烏龍茶・紅茶は\nすべて同じ植物から作られる',
  'ミルクティーには、コクの強いアッサムが合う',
  'お湯は沸かしたてを使うと、茶葉がよく開く',
];
const randomTip = (n: number) => ({ id: `tip-${n}`, body: tips[n % tips.length] });

let count = 0;
const canceled = new Set<string>();

export const inventoryHandlers: RequestHandler[] = [
  http.post('/v1/teas/{tea_id}/brews', async ({ params, request, response }) => {
    const { cups } = await request.json();
    const tea = teas[params.tea_id] ?? teas['tea-earl-grey'];
    count += 1;
    return response(201).json({
      brew: {
        id: `brew-${count}`,
        tea_id: params.tea_id,
        cups,
        brewed_at: new Date().toISOString(),
        consumed_g: 2.5 * cups,
        consumed_count: null,
      },
      lots: [],
      brew_time_sec: tea.sec,
      tea: {
        id: params.tea_id,
        name: tea.name,
        maker: null,
        form: 'leaf',
        flavor_name: tea.flavor,
        origin_country: tea.origin,
        origin_region: null,
        description: null,
      },
      tip: randomTip(count),
    });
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
