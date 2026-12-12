# Backend

FastAPI と uv を使用するバックエンドです。Python 3.14 以降を使用します。

## セットアップ

リポジトリのルートから実行します。

```bash
cd apps/backend
uv sync --locked
```

## 開発サーバー

`apps/backend/` で実行します。変更すると自動で再起動します。

```bash
uv run fastapi dev src/server/api.py
```

- API ドキュメント: http://127.0.0.1:8000/docs
- ヘルスチェック: http://127.0.0.1:8000/health
- OpenAPI: http://127.0.0.1:8000/openapi.json

停止は `Ctrl+C`。自動再起動が不要な場合は `uv run server` でも起動できます。

実機のモバイルアプリから接続する場合は、以下で起動し、アプリの API 接続先に PC の LAN IP とポート 8000 を指定してください。

```bash
uv run fastapi dev src/server/api.py --host 0.0.0.0
```

## Supabase Local

Docker Desktop を起動した状態、あるいはDocker Engineがインストールされている状態で、別ターミナルの**リポジトリのルート（`apps/` と `packages/` があるディレクトリ）**から実行します。

```bash
# 初回のみ：Supabase CLI をインストール
pnpm install

# 起動
pnpm exec supabase --workdir packages start

# 起動状態・接続情報の確認
pnpm exec supabase --workdir packages status

# 停止
pnpm exec supabase --workdir packages stop
```

`--workdir packages` によって、`packages/supabase/` の設定を使用します。
初回起動時は Docker イメージのダウンロードに時間がかかります。

Supabase の設定は `packages/supabase/` にあります。DB 接続処理は今後追加します。
`/health` は API の起動のみを確認するエンドポイントです。
