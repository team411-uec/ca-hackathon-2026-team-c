import type { RequestHandler } from 'msw';

import { http } from '../http';
import { findMockTea, mockTeas, type MockTea } from '../teas';

// catalog の偽の応答

let count = 0;

function toTeaResponse(tea: MockTea) {
  return {
    id: tea.id,
    owner_user_id: tea.ownerUserId ?? null,
    name: tea.name,
    form: tea.form,
    maker: tea.maker,
    jan_code: null,
    // 共有の茶葉には内容量・入数がある。自分で作った茶葉は空（残量の入力で自分で入れる）
    net_weight_g: !tea.ownerUserId && tea.form === 'leaf' ? 60 : null,
    pieces_per_package: !tea.ownerUserId && tea.form === 'teabag' ? 10 : null,
    flavor_type: null,
    flavor_name: tea.flavorName,
    origin_country: tea.originCountry,
    origin_region: null,
    elevation_m: null,
    liquor_color: null,
    mouthfeel: null,
    rarity: null,
    seasonal_flush: null,
    has_tips: null,
    caffeine_mg: null,
    brew_temp_c: null,
    brew_time_sec: tea.brewTimeSec,
    leaf_g_per_cup: tea.form === 'leaf' ? 3 : null,
    recommended_styles: [],
    tags: [],
    description: null,
    body: tea.body,
    astringency: tea.astringency,
    sweetness: tea.sweetness,
  };
}

export const catalogHandlers: RequestHandler[] = [
  http.get('/v1/teas/{tea_id}', ({ params, response }) => {
    const tea = findMockTea(params.tea_id);
    if (!tea) return response.untyped(new Response(null, { status: 404 }));
    return response(200).json(toTeaResponse(tea));
  }),

  http.get('/v1/teas', ({ request, response }) => {
    // 本物と同じく、大文字・小文字を区別せず、名前・メーカーで探す（本物はタグでも探すが、偽の茶葉にはタグがない）
    const q = (new URL(request.url).searchParams.get('q') ?? '').trim().toLowerCase();
    const hits = mockTeas.filter((tea) =>
      `${tea.name} ${tea.maker ?? ''}`.toLowerCase().includes(q),
    );
    return response(200).json(hits.map(toTeaResponse));
  }),

  http.post('/v1/teas', async ({ request, response }) => {
    const body = await request.json();
    count += 1;
    const tea: MockTea = {
      id: `tea-created-${count}`,
      name: body.name,
      maker: body.maker ?? null,
      form: body.form,
      originCountry: body.origin_country ?? null,
      flavorName: body.flavor_name ?? null,
      brewTimeSec: 180,
      body: body.body ?? null,
      astringency: body.astringency ?? null,
      sweetness: body.sweetness ?? null,
      ownerUserId: 'mock-user',
    };
    // 手入力で作った茶葉も、探す・詳細・淹れるで使えるように、偽の茶葉の一覧に足す（偽の API が動いている間だけ残る）
    mockTeas.push(tea);
    return response(201).json(toTeaResponse(tea));
  }),
];
