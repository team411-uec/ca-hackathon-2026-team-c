import { createOpenApiHttp } from 'openapi-msw';

import type { paths } from '@/api/schema.gen';

/** openapi.json の型に合った偽の応答を書くための http */
export const http = createOpenApiHttp<paths>({ baseUrl: process.env.EXPO_PUBLIC_API_URL });
