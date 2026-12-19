import type { RecommendationsResponse, Today } from '../types';

/** API の応答を、画面で使う形に直す */
export function toToday(response: RecommendationsResponse): Today {
  return {
    items: response.items.map((item) => ({
      teaId: item.tea_id ?? undefined,
      name: item.name,
      reason: item.reason,
      drink: item.drink,
      brew: item.brew,
      inStock: item.in_stock,
    })),
    canRefresh: response.can_refresh,
  };
}
