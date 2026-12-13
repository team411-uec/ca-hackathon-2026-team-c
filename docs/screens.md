# 画面一覧と画面遷移

下のタブは「ホーム」「在庫」「登録」「設定」の4つにします。デモの中心は「登録」タブからの写真登録です。

## 画面遷移

```mermaid
flowchart TD
  start([アプリ起動]) --> login{ログイン済み？}
  login -- いいえ --> welcome[ようこそ<br/>匿名で始める / Google / Apple]
  welcome --> prefs[好みの登録]
  login -- はい --> home
  prefs --> home

  subgraph tabs["下のタブ"]
    home[ホーム<br/>今日のおすすめ]
    inventory[在庫一覧]
    register[登録<br/>カメラ]
    settings[設定]
  end

  home -- 条件を入れて頼む --> ask[条件入力<br/>気分・水色・お菓子・文章]
  ask --> home
  home -- 候補を選ぶ --> detail

  inventory -- 茶葉を選ぶ --> detail[茶葉の詳細<br/>情報・在庫・星評価]
  inventory -- 編集 --> lotEdit[在庫の編集<br/>個数・残りの割合・保存容器]
  detail -- 淹れる --> cups[杯数を選ぶ]
  cups --> timer[抽出タイマー<br/>茶葉情報・tips]
  timer -- 終わり --> rate[星評価]
  rate --> inventory
  detail -- 情報を直す --> edit[茶葉情報の編集<br/>自分用メモ / みんなの情報]
  detail -- 履歴を見る --> history[編集履歴<br/>戻す]

  register --> camera[撮影・バーコード読み取り]
  camera --> candidates[候補の選択<br/>一致・似ている茶葉]
  candidates -- 候補を選ぶ --> amount[個数・残りの割合の入力]
  candidates -- 該当なし --> draft[下書きの確認・修正]
  draft --> amount
  amount --> done[登録完了]
  done --> inventory
  register -- 手入力 --> search[茶葉を検索]
  search -- 見つかった --> amount
  search -- 見つからない --> manual[手入力で新しい茶葉<br/>自分専用]
  manual --> amount
  register -- 写真で調べる --> imageSearch[写真で茶葉を探す]
  imageSearch --> detail

  settings --> prefs
  settings --> account[アカウント連携<br/>匿名→Google / Apple]
```

## 画面一覧

| 画面 | 主な内容 | 使うAPI |
| --- | --- | --- |
| ようこそ | 匿名で始める・Google・Apple のボタン | Supabase Auth、`GET /me` |
| 好みの登録 | 飲み方・味の好み（3段階×3）・フレーバー系統・カフェイン | `PUT /me/preferences` |
| ホーム | 在庫からの候補・在庫にない候補、理由と飲み方 | `GET /recommendations` |
| 条件入力 | 気分・水色・お菓子・自由な文章 | `POST /recommendations` |
| 在庫一覧 | 残り杯数（個数）、在庫切れ予想日、劣化が早いものの強調 | `GET /lots` |
| 在庫の編集 | 個数・残りの割合スライダー・1杯分の使用量・保存容器・開封日 | `PATCH /lots/{lot_id}` |
| 茶葉の詳細 | フレーバー・産地・特徴（AI推定かどうかの表示）、在庫、星評価、淹れるボタン | `GET /teas/{tea_id}` |
| 茶葉情報の編集 | 項目ごとに「自分用メモとして保存」か「みんなの茶葉情報を直す」を選ぶ。主観的な項目は自分用メモだけ | `PUT /teas/{tea_id}/notes`、`PATCH /teas/{tea_id}` |
| 編集履歴 | 共有の茶葉情報を誰がいつ何に変えたか、1つ前に戻す | `GET /teas/{tea_id}/edits`、`POST /teas/{tea_id}/edits/{edit_id}/revert` |
| 杯数を選ぶ | 杯数（初期値1） | `POST /teas/{tea_id}/brews` |
| 抽出タイマー | 残り時間、時間の調整、茶葉情報、tips、取り消し | `GET /tips/random`、`DELETE /brews/{brew_id}` |
| 星評価 | 星3段階とメモ | `PUT /teas/{tea_id}/rating` |
| 撮影 | カメラ、バーコード読み取り | `POST /registrations/analyze` |
| 候補の選択 | 一致した茶葉、似ている茶葉の上位、「該当なし」 | （analyze の結果） |
| 下書きの確認・修正 | AI が読み取った項目の確認 | （analyze の結果） |
| 個数・残りの割合の入力 | ティーバッグは個数、リーフは1杯分の使用量と残りの割合 | `POST /registrations/confirm` |
| 茶葉を検索 | 名前・メーカーで検索 | `GET /teas?q=` |
| 手入力で新しい茶葉 | 全項目の入力（自分専用として保存） | `POST /teas` |
| 写真で茶葉を探す | 個包装を撮って「どんな茶葉だったか」を引く | `POST /teas/search-by-image` |
| 設定 | 好みの変更、アカウント連携、通知の許可 | `PUT /me/push-token` |
