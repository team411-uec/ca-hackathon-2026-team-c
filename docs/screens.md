# 画面一覧と画面遷移

画面の見た目と文言は Figma（[紅茶](https://www.figma.com/design/czMJCInZm1n92XEIgMAEKC/%E7%B4%85%E8%8C%B6)）を原本にします。この資料には、画面の一覧と遷移、各画面で使う API をまとめます。Figma と食い違ったときは Figma に合わせて、この資料を直してください。

下のタブは「ホーム」「ストック」「設定」の3つにします。茶葉の登録は、ストックの「新規で追加」から始めます。デモの中心は、新規追加からの写真登録です。

## 画面遷移

```mermaid
flowchart TD
  start([アプリ起動]) --> session{セッションあり？}
  session -- いいえ --> anon[自動で匿名ログイン]
  anon --> prefsCheck
  session -- はい --> prefsCheck{好みを登録済み？}
  prefsCheck -- いいえ --> prefs[好みの登録]
  prefs --> home
  prefsCheck -- はい --> home

  subgraph tabs["下のタブ"]
    home[ホーム<br/>今日のおすすめ]
    stock[ストック<br/>カードを開くと蒸らし時間・杯数・入れる]
    settings[設定<br/>アカウント連携・好み・通知]
  end

  home -- おすすめを変える --> mood[気分を選ぶ<br/>気分 → ホット/アイス → ミルク]
  mood --> home
  home -- 候補を選ぶ --> detail

  stock -- 紅茶を入れる --> timer[抽出タイマー<br/>Tips・茶葉の情報・取り消し]
  timer -- 終わり --> rate[星評価]
  rate --> stock
  stock -- 詳しく見る --> detail[茶葉の詳細<br/>情報・在庫・星評価]
  stock -- 編集 --> lotEdit[在庫の編集<br/>個数・残りの割合・保存容器]
  detail -- 情報を直す --> edit[茶葉情報の編集<br/>自分用メモ / みんなの情報]
  detail -- 履歴を見る --> history[編集履歴<br/>戻す]

  stock -- 新規で追加 --> add[新規追加<br/>撮って登録 / 茶葉を探す]
  add -- 撮る --> matched{JANコードが一致？}
  matched -- はい --> amount[個数・残りの割合の入力]
  matched -- いいえ --> candidates[候補の選択<br/>似ている茶葉]
  candidates -- 候補を選ぶ --> amount
  candidates -- 該当なし --> draft[下書きの確認・修正]
  draft --> amount
  add -- 探す --> search[茶葉を探す<br/>名前・個包装の写真]
  search -- 在庫に追加 --> amount
  search -- 詳しく見る --> detail
  search -- 見つからない --> manual[手入力で新しい茶葉<br/>自分専用]
  manual --> amount
  amount --> stock

  settings --> prefs
```

- 撮って登録で JAN コードが登録済みの茶葉と一致したときは、候補の選択と下書きの確認を飛ばして、個数・残りの割合の入力に進む
- 茶葉を探すでは、名前でも個包装の写真でも探せる。結果の茶葉ごとに「在庫に追加」と「詳しく見る」を出す

## 画面一覧

「Figma」の列は、Figma に画面があるかを表します。「未」の画面は、まだ描いていないだけで仕様には残っています。

| 画面 | 主な内容 | 使うAPI | Figma |
| --- | --- | --- | --- |
| 好みの登録 | 飲み方・味の好み（3段階×3）・フレーバー系統・カフェイン | `PUT /me/preferences` | 未 |
| ホーム | 本日のおすすめ（在庫からの候補・在庫にない候補、理由と飲み方）、「おすすめを変える」 | `GET /recommendations` | あり |
| 気分を選ぶ | 気分（すっきり・ほっと・シャキッ・のんびり・華やか・冒険）→ ホット/アイス → ミルクあり/なしの3ステップと、作り直している間の表示 | `POST /recommendations` | あり |
| ストック | 茶葉のカードの一覧（残り杯数・在庫切れ予想日・劣化が早いものの強調）。カードを開くと蒸らし時間・杯数・「紅茶を入れる」 | `GET /lots`、`POST /teas/{tea_id}/brews` | あり（予想日と劣化の表示は未） |
| 在庫の編集 | 個数・残りの割合スライダー・1杯分の使用量・保存容器・開封日 | `PATCH /lots/{lot_id}`、`DELETE /lots/{lot_id}` | 未 |
| 抽出タイマー | 残り時間、一時停止、やり直し、Tips、茶葉の情報、取り消し | `GET /tips/random`、`DELETE /brews/{brew_id}` | あり（取り消しは未） |
| 星評価 | 星3段階とメモ | `PUT /teas/{tea_id}/rating` | 未 |
| 茶葉の詳細 | フレーバー・産地・特徴（AI推定かどうかの表示）、在庫、星評価 | `GET /teas/{tea_id}` | 未 |
| 茶葉情報の編集 | 項目ごとに「自分用メモとして保存」か「みんなの茶葉情報を直す」を選ぶ。主観的な項目は自分用メモだけ | `PUT /teas/{tea_id}/notes`、`PATCH /teas/{tea_id}` | 未 |
| 編集履歴 | 共有の茶葉情報を誰がいつ何に変えたか、1つ前に戻す | `GET /teas/{tea_id}/edits`、`POST /teas/{tea_id}/edits/{edit_id}/revert` | 未 |
| 新規追加 | 撮って登録（カメラ・バーコード読み取り）と、茶葉を探すの2つの入口 | `POST /registrations/analyze` | あり（2つ目の入口は「茶葉を探す」に変える） |
| 候補の選択 | 似ている茶葉の上位、「該当なし」 | （analyze の結果） | 未 |
| 下書きの確認・修正 | AI が読み取った項目の確認 | （analyze の結果） | 未 |
| 個数・残りの割合の入力 | ティーバッグは個数、リーフは1杯分の使用量と残りの割合 | `POST /registrations/confirm`、`POST /lots` | 一部（Figma の杯数のステッパーは仮） |
| 茶葉を探す | 名前・メーカーか個包装の写真で探し、結果から在庫に追加する | `GET /teas?q=`、`POST /teas/search-by-image` | 未 |
| 手入力で新しい茶葉 | 全項目の入力（自分専用として保存） | `POST /teas` | 未 |
| 設定 | アカウント連携（ゲスト利用中 → Google / Apple、連携済みならログアウト）、好みの変更、通知の許可 | Supabase Auth、`PUT /me/push-token` | あり（好みの変更・通知の許可は未） |

- ようこそ画面は置かない。初めて起動したときは、自動でゲスト（匿名ログイン）として始める
- 在庫の量は、Figma では「杯」で入力しているが仮とする。入力はティーバッグなら個数、リーフなら残りの割合で受け、表示だけを「残り7杯」のような杯数にする（spec.md の「在庫・残量管理」）
- ログアウトは、Google か Apple と連携済みのときだけ出す

ログアウトを連携済みのときだけにするのは、ゲストのままログアウトすると同じアカウントに戻れず、登録した在庫をすべて失うからだ。
