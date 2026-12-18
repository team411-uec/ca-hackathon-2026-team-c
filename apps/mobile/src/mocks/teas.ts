// 偽の API（handlers/）が共通で使う茶葉。id は本物と違って uuid の形ではない

export type MockTea = {
  id: string;
  name: string;
  maker: string | null;
  form: 'leaf' | 'teabag';
  originCountry: string | null;
  flavorName: string | null;
  brewTimeSec: number;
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
  },
  {
    id: 'tea-darjeeling',
    name: 'ダージリン',
    maker: null,
    form: 'leaf',
    originCountry: 'インド',
    flavorName: null,
    brewTimeSec: 210,
  },
  {
    id: 'tea-assam',
    name: 'アッサム',
    maker: null,
    form: 'teabag',
    originCountry: 'インド',
    flavorName: null,
    brewTimeSec: 240,
  },
];

export const findMockTea = (id: string) => mockTeas.find((t) => t.id === id);
