# Worker（API のデプロイ）

FastAPI（`apps/backend`）を Cloudflare Containers で動かすための Worker です。受けたリクエストを、すべてコンテナの FastAPI に渡します。構成の考え方は `docs/architecture.md` の「デプロイ」にあります。

```text
アプリ ──HTTPS──▶ Worker（team-c-api）──▶ コンテナ（apps/backend/Dockerfile、standard-1 を1台）
```

- コンテナは、名前を固定した1つの Durable Object（`src/index.ts` の `Api`）が起動・停止する。なので1台だけ動く（Containers の `durable_object` 方式）
- コンテナは10分使われないとスリープし、次のリクエストで起動し直す
- FastAPI の環境変数は Worker のシークレットに入れておき、コンテナを起動するときに渡す（`src/index.ts` の `API_ENV_NAMES`）
- `X-Forwarded-Proto` と `X-Forwarded-For` は Worker が上書きしてから渡す（クライアントが偽れないように）

## 手元で動かす

Docker（OrbStack や Docker Desktop など）を起動しておきます。コンテナから手元の Supabase に届くように、DB のホストは `host.docker.internal` にします。

```sh
# ルートで
pnpm install
pnpm exec supabase --workdir packages start

# apps/worker で
cp .dev.vars.example .dev.vars
pnpm dev
curl http://localhost:8787/health      # {"status":"ok"}
curl http://localhost:8787/health/db   # {"database":"ok"}
```

最初のリクエストはイメージのビルドとコンテナの起動を待つので、時間がかかります。

## デプロイ

### 最初の1回だけ

1. Cloudflare のアカウントで Workers Paid プラン（月5ドル）を契約する。Containers は Paid プランでしか使えない
2. `apps/worker` で `pnpm exec wrangler login` を実行し、ブラウザでログインする
3. 下の「デプロイする」でデプロイし、`/health` が返ることを確かめる
4. シークレットを登録する。値は本番の Supabase などから取る（`docs/architecture.md` の「環境変数（FastAPI）」）

   ```sh
   pnpm exec wrangler secret put DATABASE_URL
   pnpm exec wrangler secret put SUPABASE_URL
   pnpm exec wrangler secret put SUPABASE_JWKS_URL
   pnpm exec wrangler secret put SUPABASE_SERVICE_ROLE_KEY
   pnpm exec wrangler secret put SAKURA_AI_API_KEY
   pnpm exec wrangler secret put YAHOO_CLIENT_ID
   pnpm exec wrangler secret put INTERNAL_JOB_TOKEN
   ```

   まだ値がないものは飛ばしてよい（登録していない変数は、コンテナに渡さない）。デプロイより前に登録しようとすると、空の Worker を作るかを聞かれるので、先にデプロイする

### デプロイする

```sh
# apps/worker で
pnpm run deploy
```

- `pnpm deploy` は pnpm 自身のコマンドなので、`pnpm run deploy` と書く
- Docker でイメージをビルドしてから送るので、Docker を起動しておく
- デプロイが終わると Worker の URL（`https://team-c-api.<アカウント>.workers.dev`）が表示される
- 環境変数はコンテナを起動するときに渡すので、シークレットを変えたあとは、コンテナが起動し直すまで古い値のまま（実際のデプロイで確かめたら、ここを直す）

## デモの前にコンテナを起こす

スリープからの最初のリクエストは、コンテナの起動を待つので遅くなります。デモの数分前に `/health` を呼んでおきます。

```sh
curl -w ' %{http_code} %{time_total}s\n' https://team-c-api.<アカウント>.workers.dev/health
```

`{"status":"ok"} 200` が返れば起きています。10分使わないと、またスリープします。デモの途中に間が空くときは、もう一度呼んでください。

## ログを見る

```sh
pnpm exec wrangler tail
```

コンテナの状態とログは、ダッシュボードの Workers & Pages → Containers でも見られます。
