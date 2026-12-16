import type { RequestHandler } from 'msw';

// recommendation の偽の応答。API が openapi.json に入ったら、../http の http で書く。
// 例: http.get('/v1/recommendations', ({ response }) => response(200).json({ ... }))
export const recommendationHandlers: RequestHandler[] = [];
