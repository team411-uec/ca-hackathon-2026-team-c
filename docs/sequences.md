# 主要な処理の流れ

アプリ・FastAPI・外部サービスのやり取りを、機能ごとに図にしています。ユーザーが何をできるかは [usecases.md](usecases.md)、エンドポイントの一覧は [api.md](api.md) にあります。

- 図は、ユーザーの操作を受けたアプリが FastAPI を呼ぶところから始める
  - ユーザーの操作そのものは、usecases.md のユースケース図に書く
- 1回の API 呼び出しで DB を読み書きするだけの操作は、図にしない
  - 例：自分用メモの保存、在庫の編集、星評価、好みの登録
  - これらは usecases.md の表に API だけ書く
- 1つの機能の図が大きくなるときは、意味のまとまりごとに分ける

## 1. 写真から登録

写真から登録は、次の4つに分かれる。1-1 と 1-2 は、1回の `POST /registrations/analyze` の中で続けて行う。

1. 既存の茶葉を探す
2. 新しい茶葉の下書きを作る
3. 登録を確定する
4. 登録後に茶葉の情報を補う（新しい茶葉のときだけ、非同期）

### 1-1. 既存の茶葉を探す

```mermaid
sequenceDiagram
  participant A as アプリ
  participant F as FastAPI
  participant S as SigLIP 2
  participant D as DB・Storage

  A->>F: POST /registrations/analyze（写真・JANコード）
  F->>D: 写真を Storage に保存
  alt JANコードあり
    F->>D: teas を jan_code で検索
  else JANコードなし
    F->>S: 写真をベクトル化
    S-->>F: 画像ベクトル
    F->>D: tea_images を類似度で検索（上位5件）
  end
  alt JANコードが一致した
    F-->>A: 一致した茶葉
  else それ以外
    Note over F: 1-2 で下書きを作り、類似候補と一緒に返す
  end
```

### 1-2. 新しい茶葉の下書きを作る

```mermaid
sequenceDiagram
  participant F as FastAPI
  participant Y as Yahoo!ショッピング
  participant V as AI Engine（VLM）
  participant D as DB
  participant A as アプリ

  opt JANコードあり
    F->>Y: JANコードで商品検索
    Y-->>F: 商品名・メーカー・説明文
    F->>F: 商品名と説明文から全体量g・個数を抜き出す
  end
  opt まだ埋まらない項目がある
    F->>D: ai_usage で回数上限を確認（1人1日8回、全ユーザー合計の月の上限）
    F->>V: パッケージ写真の文字や、個包装の見た目を読み取る
    V-->>F: 記載事項・推定した茶葉（JSON）
    F->>F: JSONスキーマで検証（壊れていたら使わない）
  end
  F-->>A: 類似候補（1-1 の結果）と、新しい茶葉の下書き
```

下書きで埋まらなかった必須項目は、確認画面でユーザーが入力する。

### 1-3. 登録を確定する

```mermaid
sequenceDiagram
  participant A as アプリ
  participant F as FastAPI
  participant D as DB・Storage

  A->>F: POST /registrations/confirm（選んだ茶葉、または直した下書き・在庫の情報）
  opt 新しい茶葉
    F->>D: teas を作成する
    F->>D: ユーザーが下書きから直した項目を tea_edits に残す
  end
  F->>D: inventory_lots を作成する
  F->>D: tea_images に写真とベクトルを保存する
  F-->>A: 登録した在庫
```

### 1-4. 登録後に茶葉の情報を補う（非同期）

```mermaid
sequenceDiagram
  participant F as FastAPI
  participant V as AI Engine（LLM・埋め込み）
  participant D as DB

  F->>V: 空欄の項目（フレーバー分類・産地・標高など）を補う
  V-->>F: 補った項目（JSON）
  F->>F: JSONスキーマで検証
  F->>D: teas の空欄だけを埋める（値がある項目は書き換えない）
  F->>D: tea_field_sources に ai と記録する
  F->>V: 茶葉の説明文を埋め込む
  V-->>F: 説明文ベクトル
  F->>D: tea_feature_vectors に保存する
```

## 2. 写真で茶葉を探す

```mermaid
sequenceDiagram
  participant A as アプリ
  participant F as FastAPI
  participant S as SigLIP 2
  participant D as DB

  A->>F: POST /teas/search-by-image（写真）
  F->>S: 写真をベクトル化
  S-->>F: 画像ベクトル
  F->>D: tea_images（全ユーザー分のベクトル）を類似度で検索
  F->>D: 候補の茶葉情報と、本人の自分用メモを取得
  F-->>A: 候補の茶葉情報（他の人の写真は含めない）
```

## 3. 紅茶を入れる

### 3-1. 入れる

```mermaid
sequenceDiagram
  participant A as アプリ
  participant F as FastAPI
  participant D as DB

  A->>F: POST /teas/{tea_id}/brews（杯数）
  F->>D: その茶葉の在庫を、開封済み→開封日の古い順に取得
  F->>D: brew_logs と brew_log_lots を追加し、各在庫の残量を減らす
  F->>D: 未開封の在庫から減らしたら、開封日を今日にする
  F->>D: 蒸らし時間（自分用メモ → teas の推奨値の順）と tips を1件取得
  F-->>A: 記録・残量・蒸らし時間・茶葉情報・tips
  A->>A: タイマーを始める
```

### 3-2. 淹れた記録を取り消す

```mermaid
sequenceDiagram
  participant A as アプリ
  participant F as FastAPI
  participant D as DB

  A->>F: DELETE /brews/{brew_id}
  F->>D: brew_log_lots から、減らした在庫と量を取得
  F->>D: 各在庫の残量を戻し、brew_logs に canceled_at を入れる
  F-->>A: 戻したあとの残量
```

## 4. 今日のおすすめ

### 4-1. おすすめを返す

```mermaid
sequenceDiagram
  participant A as アプリ
  participant F as FastAPI
  participant D as DB

  A->>F: GET /recommendations（緯度・経度）
  F->>D: recommendation_cache を確認
  alt 今日の分がある
    F-->>A: キャッシュした提案
  else ない
    Note over F: 4-2 でおすすめを作る
    F->>D: recommendation_cache に保存
    F-->>A: 作った提案
  end
```

### 4-2. おすすめを作る

```mermaid
sequenceDiagram
  participant F as FastAPI
  participant W as Open-Meteo
  participant D as DB
  participant V as AI Engine（LLM）

  F->>W: 気温を取得
  F->>D: 好み・在庫・星評価・淹れた記録を取得
  F->>D: 説明文ベクトルで似た茶葉を検索（pgvector）
  F->>F: 好みとの一致で加点し、星評価で上げ下げする
  F->>F: 候補の1件を、好みから外れた茶葉から選ぶ
  F->>D: ai_usage で全ユーザー合計の月の上限を確認
  alt 上限に達していない
    F->>V: 絞った候補を渡し、並べ替えと理由付けを頼む
    V-->>F: 在庫からの候補・在庫にない候補（JSON）
  else 上限に達している
    F->>F: LLM を使わず、似ている度合いの順に並べる
  end
  F->>D: 在庫にない候補を teas と照合する
  Note over F,D: teas にあれば商品名で紐付け、なければ種類名のまま
```

### 4-3. 条件を伝えて提案し直す

```mermaid
sequenceDiagram
  participant A as アプリ
  participant F as FastAPI
  participant D as DB

  A->>F: POST /recommendations（気分・ホット/アイス・ミルク）
  F->>D: ai_usage で回数上限を確認（1人1日1回、全ユーザー合計の月の上限）
  alt 上限に達している
    F-->>A: 429
  else まだ使える
    Note over F: 条件を加えて 4-2 を行う
    F-->>A: 提案
  end
```

## 5. 共有の茶葉情報を直す

### 5-1. 直す

```mermaid
sequenceDiagram
  participant A as アプリ
  participant F as FastAPI
  participant D as DB
  participant V as AI Engine（埋め込み）

  A->>F: PATCH /teas/{tea_id}（項目と値）
  F->>F: 共有で直せる項目か確認する
  alt 直せない項目
    F-->>A: 422（自分用メモとして保存するよう案内する）
  else 直せる項目
    F->>D: teas を更新し、tea_edits に変更前後の値を残す
    F->>D: tea_field_sources を user にする
    F->>V: 茶葉の説明文を埋め込み直す
    V-->>F: 説明文ベクトル
    F->>D: tea_feature_vectors を更新する
    F-->>A: 更新後の茶葉情報
  end
```

### 5-2. 編集を戻す

```mermaid
sequenceDiagram
  participant A as アプリ
  participant F as FastAPI
  participant D as DB

  A->>F: POST /teas/{tea_id}/edits/{edit_id}/revert
  F->>D: その編集の変更前の値で teas を更新する
  F->>D: 戻したことを tea_edits に残す（reverted_edit_id）
  Note over F,D: 説明文ベクトルも 5-1 と同じように作り直す
  F-->>A: 更新後の茶葉情報
```

## 6. 在庫切れのプッシュ通知（毎日）

```mermaid
sequenceDiagram
  participant C as 定期実行（systemd timer）
  participant F as FastAPI
  participant D as DB
  participant E as Expo Push
  participant A as アプリ

  C->>F: POST /internal/jobs/stock-alerts（共有トークン）
  F->>D: 全ユーザーの在庫と、直近30日の淹れた記録を取得
  F->>F: 茶葉ごとに在庫切れ予想日を計算する（記録3回未満は除く）
  F->>D: stock_alerts で、通知済みの茶葉を除く
  F->>E: 予想日まで3日以内の茶葉があるユーザーに通知を送る
  F->>D: stock_alerts に送った記録を残す
  E-->>A: プッシュ通知
```
