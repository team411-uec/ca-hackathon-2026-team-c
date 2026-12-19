import { registrationFixture, resolvePhotoRegistration } from './registration-photo';

test('登録済みのJANは茶葉を選択して残量入力に進む', () => {
  expect(resolvePhotoRegistration(registrationFixture.jan)).toEqual({
    href: '/stock/add/amount',
    selectedTeaId: registrationFixture.id,
    recognizedTeaName: registrationFixture.name,
  });
});

test.each([undefined, '4900000000016'])('JANなし・未登録では候補選択に進む（%s）', (jan) => {
  expect(resolvePhotoRegistration(jan)).toEqual({
    href: '/stock/add/candidates',
    selectedTeaId: undefined,
    recognizedTeaName: undefined,
  });
});
