import type { RequestHandler } from 'msw';

// account の偽の応答。API が openapi.json に入ったら、../http の http で書く。
// 例: http.get('/v1/me', ({ response }) => response(200).json({ ... }))
export const accountHandlers: RequestHandler[] = [];
