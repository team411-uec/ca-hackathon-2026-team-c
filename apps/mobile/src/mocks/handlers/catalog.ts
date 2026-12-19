import type { RequestHandler } from 'msw';

import { http } from '../http';
import { findMockTea } from '../teas';

// catalog の偽の応答
export const catalogHandlers: RequestHandler[] = [
  http.get('/v1/teas/{tea_id}', ({ params, response }) => {
    const tea = findMockTea(params.tea_id);
    if (!tea) return response.untyped(new Response(null, { status: 404 }));
    return response(200).json({
      id: tea.id,
      owner_user_id: null,
      name: tea.name,
      form: tea.form,
      maker: tea.maker,
      jan_code: null,
      net_weight_g: null,
      pieces_per_package: null,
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
    });
  }),
];
