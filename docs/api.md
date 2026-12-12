# API一覧（FastAPI）

アプリが呼ぶ API の一覧です。パスはすべて `/v1` から始め、`Authorization: Bearer <Supabase の JWT>` を付けます（`/health` と `/internal/*` を除く）。リクエストとレスポンスの詳しい形は、FastAPI が自動で出す OpenAPI（`/docs`）を正とします。

## ユーザー・好み

| メソッド | パス | 内容 |
| --- | --- | --- |
| GET | `/me` | 自分のユーザー情報と好み。初回は users の行を作る |
| PUT | `/me/preferences` | 好みの登録・更新（飲み方・味の好み・フレーバー系統・カフェイン） |
| PUT | `/me/push-token` | Expo Push のトークンを保存 |

## 登録

| メソッド | パス | 内容 |
| --- | --- | --- |
| POST | `/registrations/analyze` | 写真（multipart）と任意の JANコードを送ると、一致した茶葉・類似候補・新しい茶葉の下書きを返す。AI の読み取りは1日8回まで |
| POST | `/registrations/confirm` | 選んだ茶葉（または下書きを修正したもの）と個数・残りの割合で在庫を登録する |

## 茶葉

| メソッド | パス | 内容 |
| --- | --- | --- |
| GET | `/teas?q=` | 名前・メーカー・タグで検索（共有の茶葉と自分専用の茶葉） |
| POST | `/teas/search-by-image` | 個包装の写真から似た茶葉を上位数件返す |
| GET | `/teas/{tea_id}` | 茶葉の詳細。自分の修正を上書きした値と、項目ごとの情報源を返す |
| POST | `/teas` | 手入力で自分専用の茶葉を作る |
| PUT | `/teas/{tea_id}/overrides` | 自分用の修正（抽出時間の調整を含む） |
| DELETE | `/teas/{tea_id}/overrides/{field_name}` | 自分用の修正を取り消す |
| PUT | `/teas/{tea_id}/rating` | 星評価（1〜3）とメモ |

## 在庫

| メソッド | パス | 内容 |
| --- | --- | --- |
| GET | `/lots` | 自分の在庫一覧。残り杯数・在庫切れ予想日・劣化の目安を含む |
| POST | `/lots` | 在庫を追加（既存の茶葉に買い足し・もらい物） |
| PATCH | `/lots/{lot_id}` | 個数・残りの割合・1杯分の使用量・保存容器・開封日などを変更 |
| DELETE | `/lots/{lot_id}` | 在庫を削除（飲み切った在庫は `finished` にする） |

## 淹れる

| メソッド | パス | 内容 |
| --- | --- | --- |
| POST | `/lots/{lot_id}/brews` | 杯数を送ると、記録を追加して残量を減らす。抽出時間・茶葉情報・tips を1件返す |
| DELETE | `/brews/{brew_id}` | 淹れた記録を取り消して残量を戻す |
| GET | `/tips/random` | tips を1件返す（タイマー中に入れ替える用） |

## リコメンド

| メソッド | パス | 内容 |
| --- | --- | --- |
| GET | `/recommendations?lat=&lon=` | 「今日のおすすめ」。1日1回だけ生成し、それ以外はキャッシュを返す |
| POST | `/recommendations` | 気分・水色・お菓子・自由な文章を加えて提案し直す。1日1回まで |

## 管理者・内部

| メソッド | パス | 内容 |
| --- | --- | --- |
| POST | `/admin/tips` | tips の登録・承認（`is_admin` のユーザーだけ） |
| POST | `/admin/teas/{tea_id}/approve` | 茶葉の項目の値を承認して teas に反映（`is_admin` のユーザーだけ） |
| POST | `/internal/jobs/stock-alerts` | 在庫切れのプッシュ通知を送る。Cron Trigger から共有トークンで呼ぶ |
| GET | `/health` | 起動確認。デモ前にコンテナを起こすのにも使う |

## エラーの返し方

| 状況 | ステータス | アプリの動き |
| --- | --- | --- |
| JWT が無効 | 401 | ログインし直す |
| 他人の在庫・専用茶葉を触ろうとした | 404 | 存在しない扱い |
| AI の回数上限に達した | 429 | 「今日はここまで」と表示し、手入力を案内する |
| AI の応答が壊れていた・使えない | 503（`fallback: manual`） | 手入力の画面に切り替える |
