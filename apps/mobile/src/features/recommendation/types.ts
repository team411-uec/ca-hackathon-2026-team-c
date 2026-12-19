import type { components } from '@/api/schema.gen';

export type RecommendationsResponse = components['schemas']['RecommendationsResponse'];

/** 提案し直すときの条件（POST /v1/recommendations の本文） */
export type Conditions = components['schemas']['RefreshRequest'];

/** おすすめの候補1件。API の形（snake_case）を、画面で使う形に直したもの */
export type Suggestion = {
  /** 在庫にない候補は undefined。そのとき name は種類名 */
  teaId?: string;
  name: string;
  reason: string;
  drink: string;
  brew: string;
  inStock: boolean;
};

export type Today = {
  items: Suggestion[];
  /** その日まだ提案し直せるか */
  canRefresh: boolean;
};
