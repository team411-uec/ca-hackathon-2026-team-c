# Supabase

対象：ローカルの Supabase を動かす人と、本番の Supabase にマイグレーションや設定を反映する人

## TL;DR

- 設定は `config.jsonc`、スキーマは `migrations/` で管理する。コマンドはリポジトリのルートで `--workdir packages` を付けて流す
- 本番は Supabase のプロジェクト `co-chaba`（ref `dwqdgpmrrwflvzzdebzb`、東京）
- 本番だけに当てる値は、`config.jsonc` の `remotes.production` に書く
- 本番へは、`config diff`・`db push --remote --dry-run` で差分を確かめてから `config push`・`db push --remote` で反映する
- `db push` は `--remote` を付けないとローカルに当たる

## ローカルで動かすとき

```sh
pnpm exec supabase --workdir packages start    # 起動
pnpm exec supabase --workdir packages status   # URL とキー
pnpm exec supabase --workdir packages db reset # マイグレーションを当て直す
pnpm exec supabase --workdir packages stop     # 停止
```

- マイグレーションを足すときは `pnpm exec supabase --workdir packages migration new <名前>` でファイルを作る
- テーブルと列は `docs/er.md` に合わせる

## 本番のプロジェクト

- 名前：co-chaba（組織：co-chaba-org）
- ref：`dwqdgpmrrwflvzzdebzb`
- リージョン：Northeast Asia (Tokyo)、`ap-northeast-1`
- Postgres：17（`config.jsonc` の `major_version` と同じ）
- JWT：ES256 の非対称鍵で署名する。JWKS は `https://dwqdgpmrrwflvzzdebzb.supabase.co/auth/v1/.well-known/jwks.json`
- Data API（PostgREST）：使わないので閉じている
- メール：Resend の SMTP で、`co-chaba <no-reply@mail.hirasaka46.cc>` から送る。1時間に30通まで（Supabase）、1日100通まで（Resend の無料プラン）

作り直すときは、ダッシュボードの New project で「Specific region」のトグルを入れてから Tokyo を選ぶ。トグルを入れないと大まかな地域しか選べず、東京以外になることがある。最近のプロジェクトは最初から非対称鍵で署名するので、JWT Signing Keys への移行は要らない。JWKS が鍵を返すことだけ確かめる。

## 本番に反映するとき

最初の1回だけ、CLI にログインして本番のプロジェクトにつなぐ。

```sh
pnpm exec supabase login
pnpm exec supabase --workdir packages link --project-ref dwqdgpmrrwflvzzdebzb
```

設定（Auth・プーラーなど）は、差分を見てから送る。

```sh
pnpm exec supabase --workdir packages config diff   # 読むだけ。本番は変えない
pnpm exec supabase --workdir packages config push   # 差分をもう一度表示して、確認してから送る
```

マイグレーションも、当たるものを見てから当てる。

```sh
pnpm exec supabase --workdir packages db push --remote --dry-run
pnpm exec supabase --workdir packages db push --remote
```

- マイグレーションは main にマージしてから当てる。PR の途中で当てると、あとで日付が前のマイグレーションがマージされたときに、順番が合わなくなる
- 当てたマイグレーションは `pnpm exec supabase --workdir packages migration list --remote` で見られる
- メールの本文（`templates/`）は `config diff` で比べられない。push したあとに、ダッシュボードの Authentication → Emails で本文に `{{ .Token }}` があることを確かめる
- link したワークツリーで `supabase start` すると、ローカルの Postgres に本番と同じイメージが使われる。このイメージでは `db lint --level warning` が Supabase 側の関数（`extensions.apply_pg_net_grants`）のエラーで失敗するので、`--schema public` を付けて流す

本番の SMTP（Resend）のパスワードは API キーで、`config.jsonc` には `env(RESEND_API_KEY)` とだけ書いている。push する前に、`packages/supabase/.env`（git には入らない）に `RESEND_API_KEY=...` を書いておく。キーがないまま push すると、`env(RESEND_API_KEY)` という文字列がそのままパスワードとして送られるおそれがあるので、push の前に `.env` があることを確かめる。

`config.jsonc` の上の方の値はローカル用で、本番にもそのまま送られる。本番で違う値にしたいものだけ `remotes.production` に書く。link した（または `--remote` で指定した）プロジェクトの ref が `remotes.production.project_id` と一致したときだけ、その値で上書きされる。ローカルの `supabase start` と CI には効かない。

## 会場で大勢に試してもらうとき

- 匿名ログインの上限（1つの IP から1時間に30回）を上げる
  - `remotes.production.auth.rate_limit.anonymous_users` に値を書いて `config push` する
  - 終わったら消して、もう一度 push する
- メールの送信の上限（プロジェクト全体で1時間に30通）を上げる
  - 先に当たるのはこちらで、たとえば1時間に40人がメールアドレスを登録すると、31人目から 429 になる
  - `remotes.production.auth.rate_limit.email_sent` の値を変えて `config push` する。終わったら30に戻して push する
  - 上げても、Resend の無料プランの1日100通・月3,000通は超えられない。超えそうなときは、メールの登録を試してもらう人数を絞る
