# ユースケース

ユーザーなどがこのアプリで何をできるかをまとめています。システムの中のやり取りは [sequences.md](sequences.md)、画面の流れは [screens.md](screens.md) にあります。

## アクター

- ユーザー：アプリを使う人。匿名ログインの人も含む
- 管理者：tips を承認するチームメンバー（`users.is_admin`）
- Cron Trigger：毎日1回、在庫切れの確認を始める

## ユースケース図

図は機能のまとまりごとに3つに分けている。楕円がユースケース、`include` は「必ず一緒に行う」、`extend` は「場合によって追加で行う」を表す。

### 茶葉の登録と管理

```mermaid
flowchart LR
  user((ユーザー))

  subgraph app["紅茶管理アプリ"]
    photo([写真から登録する])
    manual([手入力で登録する])
    restock([在庫を追加する<br/>買い足し・もらい物])
    match([既存の茶葉と照合する])
    byName([名前で茶葉を探す])
    byImage([写真で茶葉を探す])
    viewLots([在庫を見る])
    editLot([在庫を編集する])
    note([自分用メモを保存する])
    shared([みんなの茶葉情報を直す])
    revert([編集を戻す])
  end

  user --- photo
  user --- manual
  user --- restock
  user --- byName
  user --- byImage
  user --- viewLots
  user --- editLot
  user --- note
  user --- shared
  user --- revert

  photo -. include .-> match
  restock -. include .-> match
  manual -. include .-> byName
  revert -. extend .-> shared
```

### 紅茶を飲む

```mermaid
flowchart LR
  user((ユーザー))

  subgraph app["紅茶管理アプリ"]
    brew([紅茶を入れる])
    tips([茶葉の情報と tips を読む])
    adjust([蒸らし時間を調整する])
    cancel([淹れた記録を取り消す])
    rate([星評価を付ける])
    today([今日のおすすめを見る])
    ask([条件を伝えて提案し直す])
  end

  user --- brew
  user --- adjust
  user --- cancel
  user --- rate
  user --- today
  user --- ask

  brew -. include .-> tips
  adjust -. extend .-> brew
  cancel -. extend .-> brew
  ask -. extend .-> today
```

### アカウント・通知・管理

```mermaid
flowchart LR
  user((ユーザー))
  admin((管理者))
  cron((Cron Trigger))

  subgraph app["紅茶管理アプリ"]
    login([匿名で使い始める])
    link([メールアドレスを登録する])
    relogin([別の端末でログインする])
    prefs([好みを登録する])
    alert([在庫切れを知らせる])
    approve([tips を承認する])
  end

  user --- login
  user --- link
  user --- relogin
  user --- prefs
  cron --- alert
  alert --- user
  admin --- approve
```

## ユースケースと画面・API・処理の流れの対応

「処理の流れ」が「なし」のものは、1回の API 呼び出しで終わるので図を作っていない。

| ユースケース | 画面（screens.md） | API（api.md） | 処理の流れ（sequences.md） |
| --- | --- | --- | --- |
| 写真から登録する | 新規追加 → 候補の選択 → 個数・残りの割合の入力 | `POST /registrations/analyze`、`POST /registrations/confirm` | 1-1〜1-4 |
| 在庫を追加する | 新規追加（カメラで登録と同じ）、または茶葉を探す → 個数・残りの割合の入力 | カメラで登録と同じ、または `POST /lots` | 1-1〜1-3 |
| 手入力で登録する | 新規追加（または茶葉を探す） → 手入力で新しい茶葉 → 個数・残りの割合の入力 | `GET /teas?q=`、`POST /teas`、`POST /lots` | なし（API を順に呼ぶ） |
| 名前で茶葉を探す | ストックまたは新規追加 → 茶葉を探す | `GET /teas?q=` | なし |
| 写真で茶葉を探す | ストックまたは新規追加 → 茶葉を探す | `POST /teas/search-by-image` | 2 |
| 在庫を見る | ストック | `GET /lots` | なし |
| 在庫を編集する | 在庫の編集 | `PATCH /lots/{lot_id}` | なし |
| 自分用メモを保存する | 茶葉情報の編集 | `PUT /teas/{tea_id}/notes` | なし |
| みんなの茶葉情報を直す | 茶葉情報の編集 | `PATCH /teas/{tea_id}` | 5-1 |
| 編集を戻す | （MVP外・将来） | `POST /teas/{tea_id}/edits/{edit_id}/revert` | 5-2 |
| 紅茶を入れる | ストック → 抽出タイマー | `POST /teas/{tea_id}/brews`、`GET /tips/random` | 3-1 |
| 蒸らし時間を調整する | 抽出タイマー | `PUT /teas/{tea_id}/notes` | なし |
| 淹れた記録を取り消す | 抽出タイマー | `DELETE /brews/{brew_id}` | 3-2 |
| 星評価を付ける | 星評価 | `PUT /teas/{tea_id}/rating` | なし |
| 今日のおすすめを見る | ホーム | `GET /recommendations` | 4-1、4-2 |
| 条件を伝えて提案し直す | 気分を選ぶ | `POST /recommendations` | 4-3 |
| 匿名で使い始める | なし（起動時に自動で匿名ログイン） | Supabase Auth、`GET /me` | なし（architecture.md の「認証の流れ」） |
| メールアドレスを登録する | 設定 → メールアドレスの登録 | Supabase Auth | なし（architecture.md の「メールアドレスの登録とログイン」） |
| 別の端末でログインする | 好みの登録、または設定 → メールアドレスでログイン | Supabase Auth、`GET /me` | なし（同上） |
| 好みを登録する | 好みの登録 | `PUT /me/preferences` | なし |
| 在庫切れを知らせる | （プッシュ通知。許可は設定で行う） | `PUT /me/push-token`、`POST /internal/jobs/stock-alerts` | 6 |
| tips を承認する | 未定 | `POST /admin/tips` | なし |
