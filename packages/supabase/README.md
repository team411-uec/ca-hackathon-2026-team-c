# Supabase

対象：ローカルの Supabase を動かす人と、本番の Supabase にマイグレーションや設定を反映する人

## TL;DR

- 設定は `config.jsonc`、スキーマは `migrations/` で管理する。コマンドはリポジトリのルートで `--workdir packages` を付けて流す
- 本番は Supabase のプロジェクト `co-chaba`（ref `dwqdgpmrrwflvzzdebzb`、東京）
- 本番だけに当てる値は、`config.jsonc` の `remotes.production` に書く
- 本番へは、`config diff`・`db push --dry-run` で差分を確かめてから `config push`・`db push --remote` で反映する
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
- メールの本文（`templates/`）は `config diff` で比べられない。push したあとに、ダッシュボードの Authentication → Emails で、本文に `{{ .Token }}` があることを確かめる
- 無料プランで Supabase 標準のメールを使う間は、テンプレートを本番に送れない（push が 400 になる）。いまは `remotes.production` で本番の初期値のまま残している
  - 外部の SMTP をつないだら、`remotes.production.auth.email` を消して push する
  - それまでは、本番の確認コードのメールにコードが入らないので、メールでの登録とログインは本番では使えない

`config.jsonc` の上の方の値はローカル用で、本番にもそのまま送られる。本番で違う値にしたいものだけ `remotes.production` に書くと、`project_id` が本番の ref と一致したときに上書きされる。いまは、Data API を閉じることと、`site_url`・メールのテンプレート・接続プーラーの上限・ベクトルを入れる Storage のバケットを本番の値のまま残すことを書いている。

## 会場で大勢に試してもらうとき

- 匿名ログインの上限（1つの IP から1時間に30回）を上げる
  - `remotes.production.auth.rate_limit.anonymous_users` に値を書いて `config push` する
  - 終わったら消して、もう一度 push する
- 外部の SMTP をまだつないでいないので、確認コードのメールは1時間に2通までで、組織のメンバーにしか届かない（`docs/architecture.md`）
