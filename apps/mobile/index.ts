// 偽の API を使うときは、画面を読み込む前に MSW を有効にする（docs/frontend.md の「バックエンドができる前の開発」）。
// import は巻き上げられて先に読み込まれるので、順番を守るために require を使う
if (process.env.EXPO_PUBLIC_API_MOCK === '1') {
  require('./src/mocks/network').enableMocking();
}

require('expo-router/entry');
