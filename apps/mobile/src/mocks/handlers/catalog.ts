import type { RequestHandler } from 'msw';

// catalog の偽の応答。API が openapi.json に入ったら、../http の http で書く。
// 例: http.get('/v1/teas/{tea_id}', ({ response }) => response(200).json({ ... }))
export const catalogHandlers: RequestHandler[] = [];
