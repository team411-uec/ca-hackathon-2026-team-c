import { delay } from 'msw';
import type { RequestHandler } from 'msw';

import { http } from '../http';
import { findMockTea } from '../teas';

// recommendation の偽の応答。今日のおすすめは最初から出ていて、提案し直せるのは1日1回まで
// （2回目は本物と同じく 429）。提案し直したあとは、次の GET でも同じ結果を返す

const earlGrey = findMockTea('tea-earl-grey');

function suggestions(drink: string, reason: string) {
  return [
    {
      tea_id: earlGrey?.id ?? null,
      name: earlGrey?.name ?? 'アールグレイ',
      in_stock: true,
      reason,
      drink,
      brew: '熱湯で3分',
    },
    {
      tea_id: null,
      name: 'ウバ',
      in_stock: false,
      reason: 'すっきりした渋みを楽しめます。',
      drink,
      brew: '熱湯で4分',
    },
  ];
}

let today = {
  items: suggestions('ホット・ストレート', 'ベルガモットの香りで気分転換。'),
  can_refresh: true,
};

export const recommendationHandlers: RequestHandler[] = [
  http.get('/v1/recommendations', ({ response }) => response(200).json(today)),
  http.post('/v1/recommendations', async ({ request, response }) => {
    // 再編中の表示を確かめられるよう、少し待つ
    await delay(800);
    if (!today.can_refresh) return response.untyped(new Response(null, { status: 429 }));
    const { temperature, milk } = await request.json();
    const drink = `${temperature === 'hot' ? 'ホット' : 'アイス'}・${milk === 'with_milk' ? 'ミルクティー' : 'ストレート'}`;
    today = { items: suggestions(drink, '選んだ気分に合わせた一杯です。'), can_refresh: false };
    return response(200).json(today);
  }),
];
