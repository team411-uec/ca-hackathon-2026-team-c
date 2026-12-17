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
