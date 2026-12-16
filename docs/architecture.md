# アーキテクチャ

アプリが直接話すのは「ログイン時の Supabase Auth」と「FastAPI」の2つだけです。DB・画像・AI・外部APIへの接続はすべて FastAPI に集めます。APIキーをアプリに持たせないためです。

## システム構成

```mermaid
flowchart LR
  subgraph device["スマホ"]
    app["アプリ<br/>Expo（React Native / TypeScript）"]
  end

  subgraph supabase["Supabase"]
    auth["Auth<br/>匿名・Google・Apple"]
    db[("Postgres＋pgvector")]
    storage["Storage<br/>茶葉の写真"]
  end

  subgraph cf["Cloudflare"]
    cron["Cron Trigger<br/>毎日1回"]
    subgraph container["Containers（standard-1）"]
      api["FastAPI"]
      siglip["SigLIP 2<br/>画像埋め込み"]
    end
  end

  subgraph external["外部サービス"]
    ai["さくらのAI Engine<br/>Qwen3-VL / LLM / テキスト埋め込み"]
    yahoo["Yahoo!ショッピング<br/>商品検索API"]
    weather["Open-Meteo"]
    expo["Expo Push"]
  end

  app -- "ログイン（SDK）" --> auth
  app -- "HTTPS＋JWT" --> api
  api --> siglip
  api --> db
  api --> storage
  api --> ai
  api --> yahoo
  api --> weather
  api --> expo
  cron --> api
  expo -. 通知 .-> app
```

## 各要素の役割

| 要素 | 役割 | 備考 |
| --- | --- | --- |
| アプリ | 画面、カメラ撮影、バーコード読み取り、位置情報の取得、タイマー | `apps/mobile`（Expo SDK 58・expo-router） |
| Supabase Auth | ログインとJWTの発行 | アプリから SDK で直接使う唯一の機能 |
| FastAPI | 認証の検証、在庫ロジック、AI呼び出しの中継、リコメンド計算 | `apps/backend`（Python 3.14・uv） |
| SigLIP 2 | 個包装写真のベクトル化 | FastAPI と同じコンテナ内で動かす |
| Postgres＋pgvector | 全データと埋め込みベクトル | `packages/supabase` でマイグレーション管理 |
| Storage | 茶葉の写真 | バケットは非公開。FastAPI が署名付きURLを発行する |
| さくらのAI Engine | パッケージ写真の読み取り（VLM）、情報補完とリコメンド（LLM）、説明文の埋め込み | OpenAI互換API |
| Yahoo!ショッピング | JANコードから商品名・メーカー・内容量を取得 | アプリ登録が必要 |
| Open-Meteo | リコメンド用の気温 | 無料は非商用のみ |
| Expo Push | 在庫切れのプッシュ通知 | トークンは `users.push_token` |
| Cron Trigger | 在庫切れ通知の定期実行 | 毎日1回 FastAPI の内部APIを呼ぶ |

## 認証の流れ

1. アプリが Supabase Auth でログインし、JWT（アクセストークン）を受け取る。初回は起動時に自動で匿名ログインし、あとから Google / Apple に紐付けられる
2. アプリは FastAPI への全リクエストに `Authorization: Bearer <JWT>` を付ける
3. FastAPI は Supabase の公開鍵（JWKS）で JWT を検証し、`sub` をユーザーIDとして使う
4. FastAPI は DB にサーバー用の権限で接続する。ユーザーごとの絞り込みは FastAPI のコードで行う

アプリは DB を直接読み書きしないので、RLS は「念のため全拒否」にしておけば足ります。

Supabase の JWKS は、非対称鍵で署名していないと鍵を1つも返しません。Supabase のプロジェクトを作ったら、ダッシュボードで JWT Signing Keys に移行してください。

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
| FastAPI＋SigLIP 2 | Dockerfile を Cloudflare Containers にデプロイ。SigLIP 2 のモデルはイメージに含めて、起動時のダウンロードを避ける |
| DB・Storage・Auth | Supabase のプロジェクト。スキーマは `packages/supabase/migrations` で管理 |
| アプリ | 開発中は Expo Go または開発ビルド。デモ用は EAS Build |

コンテナはしばらく使われないとスリープし、次の最初のリクエストで SigLIP 2 の読み込みが走ります。デモの前に `/health` を一度呼んで起動しておきます。

## 環境変数（FastAPI）

| 名前 | 内容 |
| --- | --- |
| `SUPABASE_URL` | Supabase のプロジェクトURL |
| `SUPABASE_JWKS_URL` | JWT 検証用の公開鍵のURL |
| `DATABASE_URL` | Postgres の接続文字列 |
| `SUPABASE_SERVICE_ROLE_KEY` | Storage 操作用 |
| `SAKURA_AI_API_KEY` | さくらのAI Engine |
| `YAHOO_CLIENT_ID` | Yahoo!ショッピング商品検索API |
| `INTERNAL_JOB_TOKEN` | Cron から内部APIを呼ぶときの共有トークン |
