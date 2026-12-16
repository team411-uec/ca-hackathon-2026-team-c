import type { RequestHandler } from 'msw';

// registration の偽の応答。API が openapi.json に入ったら、../http の http で書く。
// 例: http.post('/v1/registrations/analyze', ({ response }) => response(200).json({ ... }))
export const registrationHandlers: RequestHandler[] = [];
