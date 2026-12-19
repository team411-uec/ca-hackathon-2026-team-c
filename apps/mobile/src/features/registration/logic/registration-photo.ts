// POST /v1/registrations/analyze が openapi.json に入るまで、偽の API のときだけ使う JAN 照合用の茶葉。
// id は偽の API（src/mocks/teas.ts）の茶葉に合わせている
export const registrationFixture = {
  jan: '4901234567894',
  id: 'tea-earl-grey',
  name: 'アールグレイ',
};

export function resolvePhotoRegistration(jan?: string) {
  if (jan === registrationFixture.jan) {
    return {
      href: '/stock/add/amount',
      selectedTeaId: registrationFixture.id,
      recognizedTeaName: registrationFixture.name,
    } as const;
  }
  return {
    href: '/stock/add/candidates',
    selectedTeaId: undefined,
    recognizedTeaName: undefined,
  } as const;
}
