import type { RequestHandler } from 'msw';

// inventory の偽の応答。API が openapi.json に入ったら、../http の http で書く。
// 例: http.get('/v1/lots', ({ response }) => response(200).json({ ... }))
export const inventoryHandlers: RequestHandler[] = [];
