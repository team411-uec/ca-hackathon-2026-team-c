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
- DB 接続確認: http://127.0.0.1:8000/health/db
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

Supabase の設定は `packages/supabase/` にあります。

## DB 接続

`apps/backend/.env` に、`supabase status` で表示された DB URL を設定します。
新しく環境を作る場合は `.env.example` を `.env` にコピーして記入してください。

```dotenv
DATABASE_URL=postgresql://ユーザー名:パスワード@127.0.0.1:54322/postgres
```

`.env` は Git にコミットしません。環境変数 `DATABASE_URL` を直接設定した場合は、
`.env` よりも優先されます。変更後は FastAPI を再起動してください。

`/health/db` は DB に `SELECT 1` を実行し、接続できれば `{"database":"ok"}` を返します。
接続できない場合は HTTP 503 を返します。`/health` は API の起動のみを確認します。

各 API では `Depends(get_db)` を使用して PostgreSQL 接続を取得できます。
接続はリクエストごとに開き、正常終了時にコミット、エラー時にロールバックして閉じます。
