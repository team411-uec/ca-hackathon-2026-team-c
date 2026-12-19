import { useMutation } from '@tanstack/react-query';

import { resolvePhotoRegistration } from '../logic/registration-photo';

/**
 * 写真から茶葉を読み取れるか。
 * POST /v1/registrations/analyze が openapi.json に入るまでは、偽の API のときだけ使える
 */
export const analyzeAvailable = process.env.EXPO_PUBLIC_API_MOCK === '1';

type AnalyzeInput = { photoUri: string; janCode?: string };

// TODO: POST /v1/registrations/analyze が openapi.json に入ったら $api.useMutation に置き換え、
// 写真と JAN を multipart で送る（docs/frontend.md の「写真を送る API」）。
// 429（1人1日の上限）と 503・ai_disabled のときは、手入力へ案内する
export function useAnalyzePhoto() {
  return useMutation({
    mutationFn: async ({ janCode }: AnalyzeInput) => resolvePhotoRegistration(janCode),
  });
}
