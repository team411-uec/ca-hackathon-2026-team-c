import { toToday } from './today';

describe('toToday', () => {
  it('API の形を画面の形に直す', () => {
    const today = toToday({
      items: [
        {
          tea_id: '11111111-1111-4111-8111-111111111111',
          name: 'アールグレイ',
          in_stock: true,
          reason: 'ベルガモットの香りで気分転換。',
          drink: 'ホット・ストレート',
          brew: '熱湯で3分',
        },
      ],
      can_refresh: true,
    });
    expect(today).toEqual({
      items: [
        {
          teaId: '11111111-1111-4111-8111-111111111111',
          name: 'アールグレイ',
          inStock: true,
          reason: 'ベルガモットの香りで気分転換。',
          drink: 'ホット・ストレート',
          brew: '熱湯で3分',
        },
      ],
      canRefresh: true,
    });
  });

  it('在庫にない候補は tea_id が null で来るので、teaId を持たせない', () => {
    const [item] = toToday({
      items: [{ tea_id: null, name: 'ウバ', in_stock: false, reason: 'r', drink: 'd', brew: 'b' }],
      can_refresh: false,
    }).items;
    expect(item.teaId).toBeUndefined();
    expect(item.inStock).toBe(false);
  });
});
