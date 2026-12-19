import { splitEdits, type TeaEditValues } from './tea-edit';

const original: TeaEditValues = {
  name: 'ダージリン',
  maker: '',
  origin: 'インド',
  flavor: '',
  body: 2,
  astringency: null,
  sweetness: 1,
  impression: '',
};

describe('splitEdits', () => {
  it('変えていなければ、どちらにも何も入れない', () => {
    expect(splitEdits(original, original, {})).toEqual({ shared: {}, notes: {} });
  });

  it('保存先を決めていない項目は、自分用メモに入れる', () => {
    const draft = { ...original, origin: 'インド・ダージリン' };
    expect(splitEdits(original, draft, {})).toEqual({
      shared: {},
      notes: { origin: 'インド・ダージリン' },
    });
  });

  it('みんなの茶葉情報を選んだ項目だけ、共有に入れる', () => {
    const draft = { ...original, name: 'ダージリン FTGFOP1', maker: 'ルピシア' };
    expect(splitEdits(original, draft, { name: 'shared' })).toEqual({
      shared: { name: 'ダージリン FTGFOP1' },
      notes: { maker: 'ルピシア' },
    });
  });

  it('前後の空白は取って比べる', () => {
    const draft = { ...original, origin: ' インド ' };
    expect(splitEdits(original, draft, {})).toEqual({ shared: {}, notes: {} });
  });

  it('感想は、共有を選んでいても自分用メモにだけ入れる', () => {
    const draft = { ...original, impression: 'ミルクに合う' };
    expect(splitEdits(original, draft, { impression: 'shared' } as never)).toEqual({
      shared: {},
      notes: { impression: 'ミルクに合う' },
    });
  });

  it('味の段階も、変えたものだけ入れる', () => {
    const draft = { ...original, body: 3 as const, sweetness: 1 as const };
    expect(splitEdits(original, draft, { body: 'shared' })).toEqual({
      shared: { body: 3 },
      notes: {},
    });
  });
});
