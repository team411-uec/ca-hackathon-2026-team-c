# ER図とテーブル定義

茶葉そのものの情報（`teas`、共有）と、ユーザーが持っている在庫（`inventory_lots`、個人）を分けるのが基本の形です。`teas` はユーザー同士で編集し、変更は `tea_edits` に履歴として残します。ユーザーが自分だけに反映したい値は `user_tea_notes`（自分用メモ）に入ります。どちらの書き込みも FastAPI が行います。

## ER図

```mermaid
erDiagram
  users ||--o| user_preferences : "好み"
  users ||--o{ inventory_lots : "持っている"
  users ||--o{ brew_logs : "淹れた"
  users ||--o{ ratings : "評価した"
  users ||--o{ user_tea_notes : "メモした"
  users ||--o{ tea_edits : "編集した"
  users |o--o{ teas : "専用の茶葉を持つ"
  users ||--o{ ai_usage : "AIを使った"
  users ||--o| recommendation_cache : "今日の提案"
  users ||--o{ stock_alerts : "通知を受けた"
  teas ||--o{ stock_alerts : "通知対象"

  teas ||--o{ tea_images : "写真"
  teas ||--o| tea_feature_vectors : "説明文ベクトル"
  teas ||--o{ tea_field_sources : "項目の情報源"
  teas ||--o{ tea_edits : "編集履歴"
  teas ||--o{ user_tea_notes : "メモされる"
  teas ||--o{ inventory_lots : "在庫になる"
  teas ||--o{ ratings : "評価される"

  teas ||--o{ brew_logs : "淹れられる"
  brew_logs ||--|{ brew_log_lots : "減らした在庫"
  inventory_lots ||--o{ brew_log_lots : "減る"

  users {
    uuid id PK "auth.users.id と同じ"
    text display_name
    text push_token "Expo Push のトークン"
    bool is_admin "tips の承認用"
    timestamptz created_at
  }
  user_preferences {
    uuid user_id PK, FK
    text_array drink_styles "straight / milk / lemon / iced"
    int body "コク 1-3（軽やか〜濃厚）"
    int astringency "渋み 1-3（穏やか〜強い）"
    int sweetness "甘み 1-3（控えめ〜豊か）"
    text_array flavor_families "好きな香り floral / fruity / honey / green / roasty / smoky / spicy / woody"
    bool avoid_caffeine
    timestamptz updated_at
  }
  teas {
    uuid id PK
    uuid owner_user_id FK "NULLなら共有"
    text name
    text maker
    text jan_code "任意"
    text form "teabag / leaf"
    numeric net_weight_g "1パッケージの量"
    int pieces_per_package "ティーバッグの個数"
    text flavor_type "flavoured / scented / none"
    text flavor_name "アールグレイなど"
    text origin_country
    text origin_region "ダージリンなど"
    int elevation_m
    text liquor_color "水色"
    text mouthfeel "口当たり"
    int rarity "1-3"
    int body "コク 1-3（軽やか〜濃厚）"
    int astringency "渋み 1-3（穏やか〜強い）"
    int sweetness "甘み 1-3（控えめ〜豊か）"
    text seasonal_flush
    bool has_tips "チップ（新芽）"
    numeric caffeine_mg
    int brew_temp_c
    int brew_time_sec "推奨の蒸らし時間"
    numeric leaf_g_per_cup
    text_array recommended_styles
    text_array tags
    text description
    timestamptz created_at
    timestamptz updated_at
  }
  tea_field_sources {
    uuid tea_id PK, FK
    text field_name PK
    text source "package / ai / user"
    uuid updated_by FK "source が user のとき"
    timestamptz updated_at
  }
  tea_edits {
    uuid id PK
    uuid tea_id FK
    uuid user_id FK
    text field_name
    text old_value
    text new_value
    uuid reverted_edit_id FK "差し戻しのとき、戻した編集"
    timestamptz created_at
  }
  user_tea_notes {
    uuid user_id PK, FK
    uuid tea_id PK, FK
    text field_name PK
    text value
    timestamptz updated_at
  }
  tea_images {
    uuid id PK
    uuid tea_id FK
    uuid uploaded_by FK
    text kind "box / sachet / can / bag"
    text storage_path
    vector embedding "SigLIP 2"
    timestamptz created_at
  }
  tea_feature_vectors {
    uuid tea_id PK, FK
    text source_text "埋め込みに使った説明文"
    vector embedding "multilingual-e5-large"
    timestamptz updated_at
  }
  inventory_lots {
    uuid id PK
    uuid user_id FK
    uuid tea_id FK
    numeric total_g "リーフのみ"
    numeric remaining_g "リーフのみ"
    numeric grams_per_cup "リーフのみ"
    int total_count "ティーバッグのみ"
    int remaining_count "ティーバッグのみ"
    text container "can / zip_bag / clip_bag / box / sachet"
    date purchased_on
    date opened_on
    bool finished
    timestamptz created_at
  }
  brew_logs {
    uuid id PK
    uuid user_id FK
    uuid tea_id FK
    timestamptz brewed_at
    int cups
    numeric consumed_g
    int consumed_count
    timestamptz canceled_at "取り消したら入る"
  }
  brew_log_lots {
    uuid brew_id PK, FK
    uuid lot_id PK, FK
    numeric consumed_g
    int consumed_count
  }
  ratings {
    uuid user_id PK, FK
    uuid tea_id PK, FK
    int stars "1-3"
    text memo
    timestamptz updated_at
  }
  tips {
    uuid id PK
    text body
    text author_type "admin / llm"
    bool approved "人がチェック済みか"
    timestamptz created_at
  }
  ai_usage {
    uuid user_id PK, FK
    date used_on PK
    text feature PK "photo_read / recommend_text など"
    int count
  }
  recommendation_cache {
    uuid user_id PK, FK
    date generated_on
    jsonb payload
  }
  stock_alerts {
    uuid user_id PK, FK
    uuid tea_id PK, FK
    timestamptz sent_at
  }
```

`text_array` は Postgres の `text[]`、`vector` は pgvector の `vector(n)` を表します（Mermaid の型名に記号を書けないため）。

## テーブルごとの補足

| テーブル | 補足 |
| --- | --- |
| users | Supabase Auth の `auth.users` と同じIDで1行作る。匿名ログインでも作る |
| user_preferences | `flavor_families` は好きな香りを複数持つ。キーと画面の名前は、floral＝花、fruity＝果実、honey＝蜜、green＝若葉、roasty＝香ばしさ、smoky＝燻製、spicy＝スパイス、woody＝木。何も選ばないときは空の配列にする |
| teas | `owner_user_id` が NULL なら共有、値があればその人専用（手入力で作った茶葉）。共有の茶葉は `jan_code` で一意にする（`owner_user_id IS NULL` の部分ユニーク制約） |
| tea_field_sources | 項目ごとに、いまの値がどこから来たかを持つ。`ai` の項目は画面で「推定」と表示し、誰かが編集したら `user` になる |
| tea_edits | 共有の茶葉情報の編集履歴。1編集1項目1行。差し戻しも1行の編集として残し、`reverted_edit_id` に戻した編集を入れる |
| user_tea_notes | 自分用メモ。画面では本人にだけ teas より優先して出す。口当たり・レア度・感想・自分の蒸らし時間（`brew_time_sec`）もここに入れる |
| tea_images | 写真（`storage_path`）は `uploaded_by` の本人にだけ署名付きURLを出す。`embedding` は全ユーザーの画像検索に使う。`kind = sachet`（個包装）の写真を画像検索の基本にする。`embedding` は `vector(768)`（SigLIP 2 base の次元。onnx-community/siglip2-base-patch16-224-ONNX の vision_model_int8.onnx を実際に推論し、`pooler_output` の次元数として確認済み。issue #25 参照） |
| tea_feature_vectors | `embedding` は `vector(1024)`（multilingual-e5-large の次元）。teas の更新時に作り直す |
| inventory_lots | 買い足しごとに1行。リーフは g、ティーバッグは個数の列を使い、使わない側は NULL |
| brew_logs | 淹れた記録は茶葉単位。取り消しは削除せず `canceled_at` を入れ、`brew_log_lots` に記録した在庫に残量を戻す |
| brew_log_lots | 1回の記録で減らした在庫と量。減らす在庫の順番は spec.md の「淹れた記録」に従う（開封済み→開封日の古い順） |
| ratings | 1ユーザー1茶葉1行。付け直したら上書き |
| tips | `approved = true` のものだけ表示する |
| ai_usage | ユーザーごと・日ごと・機能ごとのAI呼び出し回数。1人1日の上限のチェックに使い、月で集計して全ユーザー合計の月の上限のチェックにも使う（設計案で追加） |
| recommendation_cache | ホームの自動リコメンドを1日1回だけ生成して保存する（設計案で追加） |
| stock_alerts | 在庫切れ通知を送った茶葉。1茶葉につき1行で、買い足すか飲み切ったら消す |

## 計算で出すもの（テーブルに持たない）

| 値 | 計算方法 |
| --- | --- |
| 残り杯数（リーフ） | `remaining_g ÷ grams_per_cup` |
| 残りの割合の入力 | スライダーの値 × `total_g` を `remaining_g` に保存 |
| 在庫切れ予想日 | 茶葉ごとに、直近30日の `brew_logs`（取り消し除く）の消費量の合計 ÷ 初めて淹れた日を1日目とした日数（最大30日）で1日あたりの消費量を出し、残量の合計を割る。記録が3回未満なら出さない（詳しくは spec.md の「在庫切れ予測」） |
| 表示用の茶葉情報 | `teas` に、本人の `user_tea_notes` を上書きした結果 |
