// 偽の API（handlers/）が共通で使う茶葉。id は本物と違って uuid の形ではない

export type MockTea = {
  id: string;
  name: string;
  maker: string | null;
  form: 'leaf' | 'teabag';
  originCountry: string | null;
  flavorName: string | null;
  brewTimeSec: number;
  /** コク・渋み・甘み（1〜3） */
  body: number | null;
  astringency: number | null;
  sweetness: number | null;
  /** 手入力で作った自分専用の茶葉の持ち主。共有の茶葉は付けない */
  ownerUserId?: string;
};

export const mockTeas: MockTea[] = [
  {
    id: 'tea-earl-grey',
    name: 'アールグレイ',
    maker: 'トワイニング',
    form: 'leaf',
    originCountry: 'スリランカ',
    flavorName: 'ベルガモット',
    brewTimeSec: 180,
    body: 2,
    astringency: 1,
    sweetness: 2,
  },
  {
    id: 'tea-darjeeling',
    name: 'ダージリン',
    maker: null,
    form: 'leaf',
    originCountry: 'インド',
    flavorName: null,
    brewTimeSec: 210,
    body: 1,
    astringency: 2,
    sweetness: 1,
  },
  {
    id: 'tea-assam',
    name: 'アッサム',
    maker: null,
    form: 'teabag',
    originCountry: 'インド',
    flavorName: null,
    brewTimeSec: 240,
    body: 3,
    astringency: 2,
    sweetness: 1,
  },
];

export const findMockTea = (id: string) => mockTeas.find((t) => t.id === id);
