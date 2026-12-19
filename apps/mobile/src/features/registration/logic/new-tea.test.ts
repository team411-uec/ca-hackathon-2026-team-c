import { emptyManualTea, toNewTeaRequest, validateManualTea, type ManualTeaForm } from './new-tea';

const filled: ManualTeaForm = {
  name: 'アールグレイ',
  form: 'leaf',
  maker: 'トワイニング',
  originCountry: 'スリランカ',
  flavorName: 'ベルガモット',
  body: 2,
  astringency: 1,
  sweetness: 3,
};

describe('validateManualTea', () => {
  it('名前と形状がそろっていれば通る', () => {
    expect(validateManualTea({ ...emptyManualTea, name: '紅茶', form: 'teabag' })).toEqual({});
  });

  it('名前が空・空白だけのときは名前の誤りを返す', () => {
    expect(validateManualTea({ ...filled, name: '' }).name).toBeDefined();
    expect(validateManualTea({ ...filled, name: '　 ' }).name).toBeDefined();
  });

  it('形状を選んでいないときは形状の誤りを返す', () => {
    expect(validateManualTea({ ...filled, form: null }).form).toBeDefined();
  });

  it('何も入れていなければ、名前と形状の両方を返す', () => {
    expect(Object.keys(validateManualTea(emptyManualTea)).sort()).toEqual(['form', 'name']);
  });
});

describe('toNewTeaRequest', () => {
  it('入れた項目を POST /v1/teas の本文にする', () => {
    expect(toNewTeaRequest(filled)).toEqual({
      name: 'アールグレイ',
      form: 'leaf',
      maker: 'トワイニング',
      origin_country: 'スリランカ',
      flavor_name: 'ベルガモット',
      body: 2,
      astringency: 1,
      sweetness: 3,
    });
  });

  it('前後の空白を取り、空の任意項目は本文に入れない', () => {
    expect(
      toNewTeaRequest({ ...emptyManualTea, name: ' 紅茶 ', form: 'teabag', maker: '  ' }),
    ).toEqual({ name: '紅茶', form: 'teabag' });
  });

  it('形状がないときは本文にできない', () => {
    expect(() => toNewTeaRequest(emptyManualTea)).toThrow();
  });
});
