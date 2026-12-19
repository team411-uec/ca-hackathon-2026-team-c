import type { QueryClient } from '@tanstack/react-query';

// 更新したあとに作り直すクエリ（docs/frontend.md の「更新したあとに作り直すクエリ」）。
// クエリのキーは openapi-react-query が作る ['get', パス, 引数] なので、パスまでで前方一致させる
const targets = {
  // 淹れたとき・取り消したとき
  brewed: ['/v1/lots', '/v1/teas/{tea_id}'],
  // 登録を確定したとき・在庫を追加・編集・削除したとき
  lotChanged: ['/v1/lots', '/v1/teas/{tea_id}'],
  // 茶葉情報を直したとき・戻したとき・自分用メモを保存したとき
  teaEdited: ['/v1/teas/{tea_id}', '/v1/teas/{tea_id}/edits'],
  // 星評価をしたとき
  rated: ['/v1/teas/{tea_id}'],
  // 手入力で新しい茶葉を作ったとき（茶葉を探す画面の検索結果に出す）
  teaCreated: ['/v1/teas'],
  // 好みを保存したとき
  preferencesSaved: ['/v1/me'],
} as const;

export type UpdateEvent = keyof typeof targets;

export async function invalidateAfter(queryClient: QueryClient, event: UpdateEvent) {
  await Promise.all(
    targets[event].map((path) => queryClient.invalidateQueries({ queryKey: ['get', path] })),
  );
}
