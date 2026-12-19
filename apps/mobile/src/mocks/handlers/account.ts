import type { RequestHandler } from 'msw';

import { http } from '../http';

// account の偽の応答。
// EXPO_PUBLIC_API_MOCK_ME で GET /me の応答を切り替える
// - 空: 好みが登録済み（ホームに進む）
// - new: 好みが未登録（好みの登録に進む）
// - error: 500（もう一度試すボタンが出る）
const meMode = process.env.EXPO_PUBLIC_API_MOCK_ME;

export const accountHandlers: RequestHandler[] = [
  http.get('/v1/me', ({ response }) => {
    if (meMode === 'error') return response.untyped(new Response(null, { status: 500 }));
    // has_preferences はまだ openapi.json にないので、型を通さずに返す
    return response.untyped(Response.json({ id: 'mock-user', has_preferences: meMode !== 'new' }));
  }),
];
