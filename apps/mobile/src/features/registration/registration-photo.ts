// analyze が生成型に入るまで、開発環境でのみ使う JAN 照合用の茶葉。
export const registrationFixture = {
  jan: '4901234567894',
  id: 'demo-earl-grey',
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
