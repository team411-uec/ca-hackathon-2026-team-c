import { PlaceholderScreen } from '@/components/ui/placeholder-screen';

// 仮の茶葉は偽の API（src/mocks/teas.ts）にしかないので、偽の API のときだけ「詳しく見る」を出す
const mock = process.env.EXPO_PUBLIC_API_MOCK === '1';

export function SearchScreen() {
  return (
    <PlaceholderScreen
      title="茶葉を探す"
      links={[
        { label: '在庫に追加', href: '/stock/add/amount' },
        ...(mock ? [{ label: '詳しく見る（仮）', href: '/teas/tea-earl-grey' } as const] : []),
        { label: '見つからない', href: '/stock/add/manual' },
      ]}
    />
  );
}
