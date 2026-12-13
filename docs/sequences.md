# 主要な処理の流れ

フロントとバックの境目を揃えるための図です。エンドポイント名は [api.md](api.md) と対応しています。

## 1. 写真から登録（最優先）

バーコードが一致すればその茶葉に確定し、なければ画像の類似度が高い候補を出してユーザーが選びます。

```mermaid
sequenceDiagram
  actor U as ユーザー
  participant A as アプリ
  participant F as FastAPI
  participant S as SigLIP 2
  participant Y as Yahoo!ショッピング
  participant V as AI Engine（VLM・LLM）
  participant D as DB・Storage

  U->>A: 写真を撮る（バーコードがあれば読み取る）
  A->>F: POST /registrations/analyze（写真・JANコード）
  F->>D: 写真を Storage に保存
  alt JANコードあり
    F->>D: teas を jan_code で検索
    alt 登録済み
      F-->>A: 一致した茶葉（確定）
    else 未登録
      F->>Y: JANコードで商品検索
      Y-->>F: 商品名・メーカー・内容量
      F->>V: パッケージ写真を読み取る
      V-->>F: 記載事項（JSON）
      F-->>A: 新しい茶葉の下書き
    end
  else JANコードなし（個包装など）
    F->>S: 写真をベクトル化
    S-->>F: 画像ベクトル
    F->>D: tea_images を類似度で検索（上位5件）
    F->>V: パッケージ写真を読み取る
    V-->>F: 記載事項（JSON）
    F-->>A: 候補の茶葉＋新しい茶葉の下書き
  end
  U->>A: 候補を選ぶ／下書きを確認・修正し、個数や残りの割合を入力
  A->>F: POST /registrations/confirm
  F->>D: teas（新規なら）・inventory_lots・tea_images を保存
  F-->>A: 登録した在庫
  Note over F,V: 新しい茶葉なら、あとから LLM で情報を補完し、説明文ベクトルを作る
```

## 2. 新しい茶葉の情報補完（登録後に非同期）

```mermaid
sequenceDiagram
  participant F as FastAPI
  participant V as AI Engine（LLM・埋め込み）
  participant D as DB

  F->>V: 記載のない項目（フレーバー分類・産地・標高など）を補完
  V-->>F: 補完した項目（JSON）
  F->>F: JSONスキーマで検証
  F->>D: teas の空欄だけを埋める（値がある項目は書き換えない）
  F->>D: tea_field_sources に ai と記録
  F->>V: 茶葉の説明文を埋め込み
  V-->>F: 説明文ベクトル
  F->>D: tea_feature_vectors を保存
```

## 3. 淹れる（タイマー・tips・在庫の減算）

```mermaid
sequenceDiagram
  actor U as ユーザー
  participant A as アプリ
  participant F as FastAPI
  participant D as DB

  U->>A: 茶葉を選んで「淹れる」、杯数を選ぶ
  A->>F: POST /teas/{tea_id}/brews（杯数）
  F->>D: 減らす在庫を決める（開封済み→開封日の古い順）
  F->>D: brew_logs と brew_log_lots を追加し、inventory_lots の残量を減らす
  F->>D: 抽出時間（本人の調整値 → teas の推奨値）とtipsを1件取得
  F-->>A: 記録・残量・抽出時間・茶葉情報・tips
  A->>A: タイマー開始、茶葉情報とtipsを表示
  opt 抽出時間を調整した
    A->>F: PUT /teas/{tea_id}/notes（brew_time_sec）
  end
  opt 誤タップで取り消し
    A->>F: DELETE /brews/{brew_id}
    F->>D: canceled_at を入れ、brew_log_lots の在庫に残量を戻す
  end
```

## 4. ホームのリコメンド

```mermaid
sequenceDiagram
  actor U as ユーザー
  participant A as アプリ
  participant F as FastAPI
  participant W as Open-Meteo
  participant V as AI Engine（LLM）
  participant D as DB

  U->>A: ホームを開く
  A->>F: GET /recommendations（緯度・経度）
  F->>D: recommendation_cache を確認
  alt 今日の分がある
    F-->>A: キャッシュした提案
  else ない
    F->>W: 気温を取得
    F->>D: 好み・在庫・星評価・淹れた記録を取得
    F->>D: 説明文ベクトルで似た茶葉を検索（pgvector）
    F->>F: 好みとの一致で加点、星評価で上げ下げ
    F->>V: 絞った候補を渡し、並べ替えと理由付け
    V-->>F: 在庫からの候補・在庫にない候補（JSON）
    F->>D: 在庫にない候補を teas と照合する（あれば商品名で紐付け、なければ種類名のまま）
    F->>D: recommendation_cache に保存
    F-->>A: 提案
  end
  opt 文章で頼む
    U->>A: 気分・水色・お菓子・自由な文章
    A->>F: POST /recommendations（条件）
    F->>D: ai_usage で回数上限を確認
    F->>V: 条件を加えて提案し直す
    F-->>A: 提案
  end
```

## 5. 茶葉情報の編集

```mermaid
sequenceDiagram
  actor U as ユーザー
  participant A as アプリ
  participant F as FastAPI
  participant D as DB

  U->>A: 茶葉の詳細で項目を直し、保存先を選ぶ
  alt 自分用メモとして保存
    A->>F: PUT /teas/{tea_id}/notes
    F->>D: user_tea_notes を保存
  else みんなの茶葉情報を直す
    A->>F: PATCH /teas/{tea_id}
    F->>F: 共有で直せる項目か確認（だめなら 422）
    F->>D: teas を更新し、tea_edits に変更前後の値を残す
    F->>D: tea_field_sources を user にする
    F->>D: 説明文ベクトルを作り直す（tea_feature_vectors）
  end
  F-->>A: 更新後の茶葉情報
  opt 間違った編集を戻す
    U->>A: 編集履歴から1つ選んで「戻す」
    A->>F: POST /teas/{tea_id}/edits/{edit_id}/revert
    F->>D: 変更前の値に戻し、戻したことも tea_edits に残す
  end
```

## 6. 在庫切れのプッシュ通知（毎日）

```mermaid
sequenceDiagram
  participant C as Cron Trigger
  participant F as FastAPI
  participant D as DB
  participant E as Expo Push
  participant A as アプリ

  C->>F: POST /internal/jobs/stock-alerts（共有トークン）
  F->>D: 全ユーザーの在庫と直近30日の淹れた記録を取得
  F->>F: 茶葉ごとに在庫切れ予想日を計算（記録3回未満は除外）
  F->>D: stock_alerts で通知済みの茶葉を除く
  F->>E: 予想日まで3日以内の茶葉があるユーザーに通知を送る
  F->>D: stock_alerts に送った記録を残す
  E-->>A: プッシュ通知
```
