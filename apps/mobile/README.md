# mobile

紅茶の在庫管理アプリ（Expo）。構成と決まりは `docs/frontend.md`、画面は `docs/screens.md` を見る。

## 始め方

```bash
pnpm install          # リポジトリのルートで
cp .env.example .env  # apps/mobile で。値は .env.example のコメントを見る
pnpm start
```

- バックエンドがなくても、`.env` の `EXPO_PUBLIC_API_MOCK=1` で偽の API（`src/mocks/`）を使って動かせる
- 起動時の匿名ログインには Supabase が要る（`pnpm exec supabase --workdir packages start`）

## よく使うコマンド

| 用途                  | コマンド             |
| --------------------- | -------------------- |
| lint                  | `pnpm lint`          |
| 整形                  | `pnpm format`        |
| 型チェック            | `pnpm typecheck`     |
| テスト                | `pnpm test`          |
| Storybook（端末）     | `pnpm storybook`     |
| Storybook（ブラウザ） | `pnpm storybook:web` |
| API の型の生成        | `pnpm gen:api`       |
