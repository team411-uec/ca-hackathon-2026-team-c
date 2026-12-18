# Backend

## 前提条件

以下のバージョン管理ツールがインストールされていること．

- uv

## 環境構築

### Supabase Localのインストール

プロジェクトのルートディレクトリで，以下のコマンドを実行し，supabase localをインストールする．

```bash
pnpm install
```

### FastAPIのインストール

`apps/backend` ディレクトリで，以下のコマンドを実行し，pythonのパッケージをインストールする．

```bash
uv sync --locked
```

### envファイルの設定

プロジェクトのルートディレクトリでSupabaseを起動し，DBのURLを取得する．
DBの起動方法，並びにDBの情報取得の方法は [DBサーバ](#dbサーバ)のセクションを参考にする．

データベースのURLを確認したら，`backend`配下に`.env`ファイルを作成し，取得したデータベースのURLを貼り付ける．
`.env`ファイルの内容は`.env.example`を参考にする．

## サーバの起動

### DBサーバ

Supabaseのコマンドはすべて，プロジェクトのルートディレクトリで行う．

Supabaseの起動

```bash
pnpm exec supabase --workdir packages start
```

Supabaseの状態を確認

```bash
pnpm exec supabase --workdir packages status
```

Supabaseを停止

```bash
pnpm exec supabase --workdir packages stop
```

### マイグレーション

スキーマは `packages/supabase/migrations/` 配下の SQL ファイルで管理する（`packages/supabase/`）。
ファイル名の日時順にすべて実行される。

マイグレーションを空の DB に当て直す（新しいマイグレーションを追加したときもこれで反映する）。

```bash
pnpm exec supabase --workdir packages db reset
```

当てた内容に問題がないか確認する（CI でも実行している）。

```bash
pnpm exec supabase --workdir packages db lint
```

新しいマイグレーションを追加するときは、以下のコマンドで日時の付いたファイルを作る。

```bash
pnpm exec supabase --workdir packages migration new <説明>
```

`apps/backend/tests/integration/` 配下の統合テスト（`pytest.mark.integration`）は、
ここで作ったテーブルに対して実DBで検証する。手元では `DATABASE_URL` に接続できないと
自動でスキップされるが、CI ではスキップすると失敗する（#92）。

### APIサーバ

APIサーバの操作は`apps/backend`ディレクトリで行う．

APIサーバの起動コマンド

```bash
uv run fastapi dev src/server/main.py --host 0.0.0.0
```

## 各種開発用URL

- API ドキュメント: http://127.0.0.1:8000/docs
- ヘルスチェック: http://127.0.0.1:8000/health
- DB 接続確認: http://127.0.0.1:8000/health/db
- OpenAPI: http://127.0.0.1:8000/openapi.json

## 本番へのデプロイ

本番は OCI の VM で、`Dockerfile` のイメージと Caddy を Docker Compose で動かす．
手順は [docs/deploy-oci.md](../../docs/deploy-oci.md)，構成ファイルは [deploy/](../../deploy/) にある．
