# ER図とテーブル定義

茶葉そのものの情報（`teas`、共有）と、ユーザーが持っている在庫（`inventory_lots`、個人）を分けるのが基本の形です。`teas` に書き込めるのは FastAPI だけで、ユーザーの修正は `user_tea_overrides` に入ります。

## ER図

```mermaid
erDiagram
  users ||--o| user_preferences : "好み"
  users ||--o{ inventory_lots : "持っている"
  users ||--o{ brew_logs : "淹れた"
  users ||--o{ ratings : "評価した"
  users ||--o{ user_tea_overrides : "修正した"
  users ||--o{ tea_field_observations : "読み取った"
  users |o--o{ teas : "専用の茶葉を持つ"
  users ||--o{ ai_usage : "AIを使った"
  users ||--o| recommendation_cache : "今日の提案"

  teas ||--o{ tea_images : "写真"
  teas ||--o| tea_feature_vectors : "説明文ベクトル"
  teas ||--o{ tea_field_sources : "項目の情報源"
  teas ||--o{ tea_field_observations : "読み取り結果"
  teas ||--o{ user_tea_overrides : "修正される"
  teas ||--o{ inventory_lots : "在庫になる"
  teas ||--o{ ratings : "評価される"

  inventory_lots ||--o{ brew_logs : "減る"

  users {
    uuid id PK "auth.users.id と同じ"
    text display_name
    text push_token "Expo Push のトークン"
    bool is_admin
    timestamptz created_at
  }
  user_preferences {
    uuid user_id PK, FK
    text_array drink_styles "straight / milk / lemon / iced"
    int astringency "渋み 1-3"
    int sweetness "甘み 1-3"
    int aroma "香りの強さ 1-3"
    text_array flavor_families "citrus / floral / fruity / spicy / none"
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
    text seasonal_flush
    bool has_tips "チップ（新芽）"
    numeric caffeine_mg
    int brew_temp_c
    int brew_time_sec "推奨抽出時間"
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
    text source "package / ai / verified_users / admin"
    timestamptz updated_at
  }
  tea_field_observations {
    uuid id PK
    uuid tea_id FK
    uuid user_id FK
    text field_name
    text value
    text source "package / ai"
    timestamptz created_at
  }
  user_tea_overrides {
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
    uuid lot_id FK
    timestamptz brewed_at
    int cups
    numeric consumed_g
    int consumed_count
    timestamptz canceled_at "取り消したら入る"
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
```

`text_array` は Postgres の `text[]`、`vector` は pgvector の `vector(n)` を表します（Mermaid の型名に記号を書けないため）。

## テーブルごとの補足

| テーブル | 補足 |
| --- | --- |
| users | Supabase Auth の `auth.users` と同じIDで1行作る。匿名ログインでも作る |
| teas | `owner_user_id` が NULL なら共有、値があればその人専用（手入力で作った茶葉）。共有の茶葉は `jan_code` で一意にする（`owner_user_id IS NULL` の部分ユニーク制約） |
| tea_field_sources | 項目ごとに、いまの値がどこから来たかを持つ。`verified_users` は複数ユーザーの結果が一致した値、`admin` は管理者が承認した値 |
| tea_field_observations | 写真の読み取りやAI補完の結果を、ユーザーごとにそのまま残す。同じ値が2人以上から出たら teas を書き換える判定に使う（設計案で追加） |
| user_tea_overrides | ユーザーの修正。画面には teas より優先して出す。抽出時間の調整（`brew_time_sec`）もここに入れる |
| tea_images | `kind = sachet`（個包装）の写真を画像検索の基本にする。`embedding` は `vector(768)`（SigLIP 2 base の次元。不確かなので実装時に確認） |
| tea_feature_vectors | `embedding` は `vector(1024)`（multilingual-e5-large の次元）。teas の更新時に作り直す |
| inventory_lots | 買い足しごとに1行。リーフは g、ティーバッグは個数の列を使い、使わない側は NULL |
| brew_logs | 取り消しは削除せず `canceled_at` を入れ、`inventory_lots` の残量を戻す |
| ratings | 1ユーザー1茶葉1行。付け直したら上書き |
| tips | `approved = true` のものだけ表示する |
| ai_usage | ユーザーごと・日ごと・機能ごとのAI呼び出し回数。上限チェックに使う（設計案で追加） |
| recommendation_cache | ホームの自動リコメンドを1日1回だけ生成して保存する（設計案で追加） |

## 計算で出すもの（テーブルに持たない）

| 値 | 計算方法 |
| --- | --- |
| 残り杯数（リーフ） | `remaining_g ÷ grams_per_cup` |
| 残りの割合の入力 | スライダーの値 × `total_g` を `remaining_g` に保存 |
| 在庫切れ予想日 | 直近30日の `brew_logs`（取り消し除く）から1日あたりの消費量を出し、残量を割る。記録が3回未満なら出さない |
| 表示用の茶葉情報 | `teas` に `user_tea_overrides` を上書きした結果 |
