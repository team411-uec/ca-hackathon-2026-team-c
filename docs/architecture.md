# アーキテクチャ

アプリが直接話すのは「ログイン時の Supabase Auth」と「FastAPI」の2つだけです。DB・画像・AI・外部APIへの接続はすべて FastAPI に集めます。APIキーをアプリに持たせないためです。

## システム構成

```mermaid
flowchart LR
  subgraph device["スマホ"]
    app["アプリ<br/>Expo（React Native / TypeScript）"]
  end

  subgraph supabase["Supabase"]
    auth["Auth<br/>匿名・メールOTP"]
    db[("Postgres＋pgvector")]
    storage["Storage<br/>茶葉の写真"]
  end

  subgraph vm["OCI の VM（Ampere A1・Docker Compose）"]
    caddy["Caddy<br/>HTTPS"]
    timer["systemd timer<br/>毎日1回"]
    subgraph container["api コンテナ"]
      api["FastAPI"]
      siglip["SigLIP 2<br/>画像埋め込み"]
    end
  end

  subgraph external["外部サービス"]
    ai["さくらのAI Engine<br/>Qwen3-VL / LLM / テキスト埋め込み"]
    yahoo["Yahoo!ショッピング<br/>商品検索API"]
    weather["Open-Meteo"]
    expo["Expo Push"]
    smtp["メール送信<br/>Resend（SMTP）"]
  end

  app -- "ログイン（SDK）" --> auth
  auth -- "確認コード" --> smtp
  smtp -. メール .-> app
  app -- "HTTPS＋JWT" --> caddy
  caddy --> api
  api --> siglip
  api --> db
  api --> storage
  api --> ai
  api --> yahoo
  api --> weather
  api --> expo
  timer --> api
  expo -. 通知 .-> app
```

## 各要素の役割

| 要素 | 役割 | 備考 |
| --- | --- | --- |
| アプリ | 画面、カメラ撮影、バーコード読み取り、位置情報の取得、タイマー | `apps/mobile`（Expo SDK 58・expo-router） |
| Supabase Auth | ログインとJWTの発行 | アプリから SDK で直接使う唯一の機能 |
| Resend | 確認コードのメール送信 | Supabase Auth から SMTP で送る。送信元は `no-reply@mail.hirasaka46.cc` |
| FastAPI | 認証の検証、在庫ロジック、AI呼び出しの中継、リコメンド計算 | `apps/backend`（Python 3.14・uv） |
| SigLIP 2 | 個包装写真のベクトル化 | FastAPI と同じコンテナ内で動かす |
| Caddy | HTTPS で受けて FastAPI に渡す。証明書は Let's Encrypt から自動で取る | `deploy/Caddyfile` |
| Postgres＋pgvector | 全データと埋め込みベクトル | `packages/supabase` でマイグレーション管理 |
| Storage | 茶葉の写真 | バケット `tea-images` は非公開。FastAPI が署名付きURLを発行する |
| さくらのAI Engine | パッケージ写真の読み取り（VLM）、情報補完とリコメンド（LLM）、説明文の埋め込み | OpenAI互換API |
| Yahoo!ショッピング | JANコードから商品名・メーカー・内容量を取得 | アプリ登録が必要 |
| Open-Meteo | リコメンド用の気温 | 無料は非商用のみ |
| Expo Push | 在庫切れのプッシュ通知 | トークンは `users.push_token` |
| systemd timer | 在庫切れ通知の定期実行 | VM の上で毎日1回 FastAPI の内部APIを呼ぶ（`deploy/systemd/`） |

## 認証の流れ

1. アプリが Supabase Auth でログインし、JWT（アクセストークン）を受け取る。初回は起動時に自動で匿名ログインし、あとからメールアドレスを登録できる（「メールアドレスの登録とログイン」参照）
2. アプリは FastAPI への全リクエストに `Authorization: Bearer <JWT>` を付ける
3. FastAPI は Supabase の公開鍵（JWKS）で JWT を検証し、`sub` をユーザーIDとして使う
4. FastAPI は DB にサーバー用の権限で接続する。ユーザーごとの絞り込みは FastAPI のコードで行う

JWT の検証条件は次のとおりです。

- 署名方式は ES256 と RS256 を許可する。JWT のヘッダーにある `alg` をそのまま信頼せず、この許可リストと JWKS の鍵に基づいて署名を検証する
- `iss` は `SUPABASE_URL` に `/auth/v1` を付けた値、`aud` は `authenticated` と一致することを確認する
- `exp` が現在時刻より後であることを確認し、時計のずれは許容しない（leeway 0 秒）
- `sub` が UUID として読み取れることを確認する。読み取れない場合は無効な JWT として扱う
- JWKS は5分間キャッシュする。キャッシュにない `kid` を受け取った場合は JWKS を再取得して一度だけ検証し直す。未知の `kid` による再取得は30秒に1回までに制限する
- JWKS の取得は5秒でタイムアウトする。有効なキャッシュを使えず、通信障害・タイムアウトなどで検証できない場合や、取得した応答が不正なJSON・形式である場合、使える鍵がない場合は503を返す。取得した JWKS に `kid` がない、または署名・claim が無効なら401を返す

アプリは DB を直接読み書きしないので、RLS は「念のため全拒否」にしておけば足ります。

Supabase の JWKS は、非対称鍵で署名していないと鍵を1つも返しません。Supabase のプロジェクトを作ったら、JWKS の URL が鍵を返すかを確かめてください。最近のプロジェクトは最初から非対称鍵で署名するので、そのままで返します。返さないときは、ダッシュボードで JWT Signing Keys に移行します。

### `/me` の初回ユーザー作成

- `GET /v1/me` はJWT検証で得た `sub` をユーザーIDとして account のユースケースへ渡す
- ユースケースはDBやSQLを直接扱わず、`UserRepository` の `get_or_create_user` を呼ぶ
- 現在の `PgUserRepository` は `users.id` を `INSERT ... ON CONFLICT (id) DO NOTHING` で作成し、そのIDの行を読み返す。同じユーザーから繰り返し呼ばれても行は増えない
- repository は `main.py` で組み立てる。差し替え方は [バックエンド構成](backend.md) を参照
- users テーブルは #10 の migration で作成される。repository の SQL はその定義に合わせ、`tests/integration/account/` で初回作成と再呼び出し時の重複防止を確認する
- 現在の `/me` 応答はユーザーIDだけ。ユーザー情報と好みを含む最終形は別途確定する（[API仕様](api.md)）

#### 現在の範囲

- users テーブルの作成と repository の初回作成・再呼び出し時の重複防止は、#10 の migration と `tests/integration/account/` で確認する
- `GET /me` は現時点ではユーザーIDだけを返す。ユーザー情報と好みを含む最終レスポンスは別途仕様を決めて実装する（[API仕様](api.md)）

## メールアドレスの登録とログイン

機種変更や再インストールのあとも同じ在庫を使えるように、メールアドレスと6桁の確認コードでログインできるようにします。登録は任意で、パスワードは使いません。

### 登録（設定の画面から）

1. 匿名ログインのまま `updateUser({ email })` を呼び、入力したアドレスに確認コードを送る
2. 届いたコードを `verifyOtp({ email, token, type: 'email_change' })` で確かめる
3. `refreshSession()` でトークンを更新する

- 手順2の `type` は `email_change` でよいことと、登録で送られるメールが「Change email address」のテンプレートになることを、ローカルの Supabase で確かめた
  - 匿名のユーザーには元のアドレスがないので、`double_confirm_changes` が有効でも、確認コードは新しいアドレスに1通だけ届く
  - 確かめたあと、`is_anonymous` は `false` になる
- 登録のコードを再送するときは、`updateUser({ email })` をもう一度呼ぶ。新しいコードが届き、古いコードは使えなくなる
  - 匿名のユーザーが `resend({ type: 'email_change' })` を呼ぶと、成功が返るのにメールは届かない
- 登録してもユーザーID（`sub`）は変わらないので、在庫の移し替えはしない
- 登録済みのアドレスのとき（`email_exists`）: 登録を止めて、ログインを案内する

### 別の端末でのログイン（好みの登録と設定の画面から）

1. `signInWithOtp({ email, options: { shouldCreateUser: false } })` で確認コードを送る
2. 届いたコードを `verifyOtp({ email, token, type: 'email' })` で確かめる

- 未登録のアドレスのとき: 登録済みのときと同じく「登録済みの場合はコードを送りました」と表示する
  - Supabase は 422（`otp_disabled`）を返すので、アプリはこのエラーを成功と同じに扱う
- その端末でゲストとして登録した在庫があるとき: コードを送る前に「この端末の在庫は引き継がれません」と確認する
  - ゲストの在庫とログイン先の在庫は統合しない

### 確認コードの決まりと Supabase の設定

- コードは6桁で、有効期限は10分にする（初期値の1時間から `otp_expiry` を600秒に変える）
- 同じ人への再送は60秒に1回までにする（`max_frequency`。超えると 429 の `over_email_send_rate_limit` が返る）
- コードの入力回数は、Supabase の IP ごとの制限（`token_verifications`）で抑える
- 匿名ログイン（`enable_anonymous_sign_ins`）、手動リンク（`enable_manual_linking`）、メールの確認（`enable_confirmations`）を有効にする
- メールのテンプレートは、リンクを消して `{{ .Token }}` を入れる
  - 対象は、登録で使う「Change email address」と、ログインで使う「Magic link or OTP」
- 本番のメールは、Resend の SMTP（無料プラン）で送る
  - 送信元は `no-reply@mail.hirasaka46.cc`。`mail.hirasaka46.cc` を Resend に登録し、DNS（Cloudflare）に認証用のレコードを置く
  - Resend の無料プランは1日100通・月3,000通まで
  - 設定は `packages/supabase/config.jsonc` の `remotes.production` に書き、API キーはリポジトリに入れない（手順は `packages/supabase/README.md`）
- 匿名ログインは同じ IP から1時間に30回までなので、会場の Wi-Fi で大勢に試してもらうときは上限を上げる

Apple のログインは有料の Apple Developer Program が必要で、チームの誰も入っていないので使いません。パスキーも、iOS では同じく有料の登録が必要な設定（Associated Domains）を使うので見送ります。電話番号は SMS が1通ごとに有料なので使いません。Google のログインは無料で使えますが、ログイン方法を1つに絞るため MVP では入れません。メールの確認コードは、偽サイトにコードを入力させる手口を防げませんが、扱うのが紅茶の在庫なので許容します。ただし、決済や個人情報を扱うようになったら見直してください。

メールを Resend の SMTP で送るのは、Supabase 標準のメールが1時間に2通までで、プロジェクトの組織のメンバーにしか届かないためです。それに、2026年6月3日以降に作った無料プランのプロジェクトは、標準のメールを使う間はテンプレートを変えられず、確認コードがメールに入りません。テンプレートは Send Email フックか有料プランでも変えられますが、SMTP をつなぐのが一番手軽です。（[メールのテンプレート](https://supabase.com/docs/guides/auth/auth-email-templates)）

参考：[匿名ユーザーの変換](https://supabase.com/docs/guides/auth/auth-anonymous/convert)、[メールOTP](https://supabase.com/docs/guides/auth/auth-email-passwordless)、[SMTP の設定](https://supabase.com/docs/guides/auth/auth-smtp)

## アプリと API の型の受け渡し

- FastAPI の OpenAPI をファイル（`apps/mobile/src/api/openapi.json`）に書き出してコミットし、そこから openapi-typescript でアプリ用の型を作る
- アプリから API を呼ぶときは openapi-fetch と openapi-react-query（TanStack Query）を使う
- ログインだけは supabase-js で Supabase Auth を直接使う
- API を変えたら型を作り直し、アプリ側の型エラーで食い違いを見つける（CI での自動化は未導入）
- アプリの中の構成は `frontend.md` にまとめている

API の約束を、ドキュメントではなく型で守るためです。アプリとバックエンドを別の人が並行して書いても、食い違いがあればすぐ分かります。

## ディレクトリ構成

```text
apps/
  mobile/              # Expo アプリ
  backend/             # FastAPI。中の構成は backend.md
deploy/                # 本番の VM で動かす構成（compose・Caddy・定期実行）
packages/
  supabase/            # マイグレーションとシードデータ
docs/
```

バックエンドは、ヘキサゴナルアーキテクチャをベースに、機能ごとのモジュール（catalog・inventory・recommendation・account）に分けます。依存のルール、モジュールの担当範囲、使うライブラリは `backend.md` にまとめています。

## AI呼び出しの方針

| 用途 | モデル | 呼ぶタイミング |
| --- | --- | --- |
| パッケージ写真の読み取り | Qwen3-VL-30B-A3B-Instruct（プレビュー） | 写真から登録するとき |
| 情報の補完 | AI Engine のチャットモデル | 新しい茶葉を登録したとき（1茶葉1回） |
| 説明文の埋め込み | multilingual-e5-large | teas を作成・更新したとき |
| 個包装写真の埋め込み | SigLIP 2（コンテナ内） | 写真を登録・検索するとき |
| リコメンド | AI Engine のチャットモデル | 「今日のおすすめ」の生成（1日1回）、気分を選んで提案し直したとき（1日1回まで） |

- 無償枠（チャット月3,000回）対策として、ホームの「今日のおすすめ」は1ユーザー1日1回だけ生成し、`recommendation_cache` に保存する
- `ai_usage` でユーザーごとの1日の回数を数え、提案し直しは1回、写真からの登録（AIの読み取り）は8回までにする
- `ai_usage` を月で集計し、全ユーザー合計がチャット月2,700回・埋め込み月9,000回（無償枠の9割、仮）に達したら、その月は AI を使う処理を止める（止めたときの動きは spec.md の「さくらのAI Engineの制約と対応」）
- AI の返却は JSON スキーマで検証し、壊れていたら手入力の画面に切り替える
- Qwen3-VL が使えなくなったら、写真の読み取りを止めて手入力にフォールバックする

## デプロイ

| 対象 | 方法 |
| --- | --- |
| FastAPI＋SigLIP 2 | OCI の Always Free の VM（VM.Standard.A1.Flex・ARM64）で、`apps/backend/Dockerfile` のイメージを Docker Compose で動かす。前に Caddy を置く。SigLIP 2 のモデルはイメージに含めて、起動時のダウンロードを避ける |
| DB・Storage・Auth | Supabase のプロジェクト。スキーマは `packages/supabase/migrations` で管理 |
| アプリ | 開発中は Expo Go または開発ビルド。デモ用は EAS Build（手順は `demo.md`） |

VM は常に起動しているので、スリープからの起動待ちはありません。手順は `deploy-oci.md` にまとめています。

- API のドメインは `hirasaka46.cc` のサブドメインにする。DNS は Cloudflare で管理し、プロキシは通さない（DNS only）
- 外に開けるのは 80 番と 443 番だけ。FastAPI の 8000 番は、Caddy とホストの `127.0.0.1` からしか届かない
  - Caddy は `/internal/*` を外から受けず、404 を返す
- 在庫切れ通知の定期実行は、VM の systemd timer から `127.0.0.1:8000` の内部APIを呼ぶ
- FastAPI から Supabase の DB へは、接続プーラー（Session pooler）を通してつなぐ（理由は `deploy-oci.md`）
- Dockerfile は特定の環境に依存させない
  - VM を確保できないときは、Cloudflare Containers などのコンテナの実行環境に移す

## 環境変数（FastAPI）

| 名前 | 内容 |
| --- | --- |
| `SUPABASE_URL` | Supabase のプロジェクトURL |
| `SUPABASE_JWKS_URL` | JWT 検証用の公開鍵のURL |
| `DATABASE_URL` | Postgres の接続文字列 |
| `SUPABASE_SERVICE_ROLE_KEY` | Storage 操作用 |
| `SAKURA_AI_API_KEY` | さくらのAI Engine |
| `SAKURA_AI_BASE_URL` | さくらのAI Engine（OpenAI互換）のエンドポイントURL |
| `YAHOO_CLIENT_ID` | Yahoo!ショッピング商品検索API |
| `INTERNAL_JOB_TOKEN` | 定期実行から内部APIを呼ぶときの共有トークン |
