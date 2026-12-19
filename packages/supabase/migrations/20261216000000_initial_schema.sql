-- docs/er.md の全テーブルを作る。
--
-- - アプリは DB を直接読み書きしない。FastAPI はテーブルの所有者（postgres）で接続するので RLS の対象外になる
--   RLS は全テーブルで有効にし、ポリシーは作らない（anon・authenticated からは全拒否）
-- - users の行は GET /me が作る。auth.users へのトリガーは作らない
-- - updated_at は FastAPI が書き込むときに入れる

create extension if not exists vector with schema extensions;

-- ---------------------------------------------------------------------------
-- ユーザー
-- ---------------------------------------------------------------------------

create table public.users (
  id uuid primary key references auth.users (id) on delete cascade,
  display_name text,
  push_token text,
  is_admin boolean not null default false,
  created_at timestamptz not null default now()
);

create table public.user_preferences (
  user_id uuid primary key references public.users (id) on delete cascade,
  drink_styles text[] not null default '{}'
    check (drink_styles <@ array['straight', 'milk', 'lemon', 'iced']),
  astringency int check (astringency between 1 and 3),
  sweetness int check (sweetness between 1 and 3),
  aroma int check (aroma between 1 and 3),
  flavor_families text[] not null default '{}'
    check (flavor_families <@ array['citrus', 'floral', 'fruity', 'spicy', 'none']),
  avoid_caffeine boolean not null default false,
  updated_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- 茶葉（共有）
-- ---------------------------------------------------------------------------

create table public.teas (
  id uuid primary key default gen_random_uuid(),
  -- NULL なら共有、値があればその人専用（手入力で作った茶葉）
  owner_user_id uuid references public.users (id) on delete cascade,
  name text not null check (name <> ''),
  maker text,
  -- JAN コードは 8 桁か 13 桁
  jan_code text check (jan_code ~ '^([0-9]{8}|[0-9]{13})$'),
  form text not null check (form in ('teabag', 'leaf')),
  net_weight_g numeric check (net_weight_g > 0),
  pieces_per_package int check (pieces_per_package > 0),
  flavor_type text check (flavor_type in ('flavoured', 'scented', 'none')),
  flavor_name text,
  origin_country text,
  origin_region text,
  elevation_m int check (elevation_m >= 0),
  liquor_color text,
  mouthfeel text,
  rarity int check (rarity between 1 and 3),
  seasonal_flush text,
  has_tips boolean,
  caffeine_mg numeric check (caffeine_mg >= 0),
  brew_temp_c int check (brew_temp_c between 0 and 100),
  brew_time_sec int check (brew_time_sec > 0),
  leaf_g_per_cup numeric check (leaf_g_per_cup > 0),
  recommended_styles text[] not null default '{}',
  tags text[] not null default '{}',
  description text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- 共有の茶葉は JAN コードで一意にする
create unique index teas_shared_jan_code_key on public.teas (jan_code)
  where owner_user_id is null;
create index teas_owner_user_id_idx on public.teas (owner_user_id);

create table public.tea_field_sources (
  tea_id uuid not null references public.teas (id) on delete cascade,
  field_name text not null,
  source text not null check (source in ('package', 'ai', 'user')),
  -- source が user のときに入れる。ユーザーを消しても情報源は残す
  updated_by uuid references public.users (id) on delete set null,
  updated_at timestamptz not null default now(),
  primary key (tea_id, field_name)
);

create table public.tea_edits (
  id uuid primary key default gen_random_uuid(),
  tea_id uuid not null references public.teas (id) on delete cascade,
  -- ユーザーを消しても共有の茶葉の履歴は残す
  user_id uuid references public.users (id) on delete set null,
  field_name text not null,
  old_value text,
  new_value text,
  -- 差し戻しのとき、戻した編集
  reverted_edit_id uuid references public.tea_edits (id) on delete set null,
  created_at timestamptz not null default now()
);

create index tea_edits_tea_id_created_at_idx on public.tea_edits (tea_id, created_at desc);

create table public.user_tea_notes (
  user_id uuid not null references public.users (id) on delete cascade,
  tea_id uuid not null references public.teas (id) on delete cascade,
  field_name text not null,
  value text,
  updated_at timestamptz not null default now(),
  primary key (user_id, tea_id, field_name)
);

create table public.tea_images (
  id uuid primary key default gen_random_uuid(),
  tea_id uuid not null references public.teas (id) on delete cascade,
  uploaded_by uuid references public.users (id) on delete set null,
  kind text not null check (kind in ('box', 'sachet', 'can', 'bag')),
  storage_path text not null unique,
  -- SigLIP 2 base（onnx-community/siglip2-base-patch16-224-ONNX の
  -- vision_model_int8.onnx）の pooler_output の次元数。issue #25 で実際に
  -- 推論して確認済み（768）
  embedding extensions.vector(768),
  created_at timestamptz not null default now()
);

create index tea_images_tea_id_idx on public.tea_images (tea_id);
create index tea_images_embedding_idx on public.tea_images
  using hnsw (embedding extensions.vector_cosine_ops);

create table public.tea_feature_vectors (
  tea_id uuid primary key references public.teas (id) on delete cascade,
  source_text text not null,
  -- multilingual-e5-large のテキスト埋め込み
  embedding extensions.vector(1024) not null,
  updated_at timestamptz not null default now()
);

create index tea_feature_vectors_embedding_idx on public.tea_feature_vectors
  using hnsw (embedding extensions.vector_cosine_ops);

-- ---------------------------------------------------------------------------
-- 在庫・淹れた記録・評価
-- ---------------------------------------------------------------------------

create table public.inventory_lots (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users (id) on delete cascade,
  tea_id uuid not null references public.teas (id) on delete cascade,
  total_g numeric check (total_g > 0),
  remaining_g numeric check (remaining_g >= 0 and remaining_g <= total_g),
  grams_per_cup numeric check (grams_per_cup > 0),
  total_count int check (total_count > 0),
  remaining_count int check (remaining_count >= 0 and remaining_count <= total_count),
  container text check (container in ('can', 'zip_bag', 'clip_bag', 'box', 'sachet')),
  purchased_on date,
  opened_on date,
  finished boolean not null default false,
  created_at timestamptz not null default now(),
  -- リーフは g、ティーバッグは個数の列を使い、使わない側は NULL
  constraint inventory_lots_unit_check check (
    (
      total_g is not null and remaining_g is not null
      and total_count is null and remaining_count is null
    ) or (
      total_count is not null and remaining_count is not null
      and total_g is null and remaining_g is null and grams_per_cup is null
    )
  )
);

create index inventory_lots_user_id_tea_id_idx on public.inventory_lots (user_id, tea_id);

create table public.brew_logs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users (id) on delete cascade,
  tea_id uuid not null references public.teas (id) on delete cascade,
  brewed_at timestamptz not null default now(),
  cups int not null check (cups > 0),
  consumed_g numeric check (consumed_g >= 0),
  consumed_count int check (consumed_count >= 0),
  -- 取り消したら入る
  canceled_at timestamptz,
  constraint brew_logs_unit_check check (num_nonnulls(consumed_g, consumed_count) = 1)
);

create index brew_logs_user_id_tea_id_brewed_at_idx on public.brew_logs (user_id, tea_id, brewed_at);

create table public.brew_log_lots (
  brew_id uuid not null references public.brew_logs (id) on delete cascade,
  lot_id uuid not null references public.inventory_lots (id) on delete cascade,
  consumed_g numeric check (consumed_g >= 0),
  consumed_count int check (consumed_count >= 0),
  primary key (brew_id, lot_id),
  constraint brew_log_lots_unit_check check (num_nonnulls(consumed_g, consumed_count) = 1)
);

create index brew_log_lots_lot_id_idx on public.brew_log_lots (lot_id);

create table public.ratings (
  user_id uuid not null references public.users (id) on delete cascade,
  tea_id uuid not null references public.teas (id) on delete cascade,
  stars int not null check (stars between 1 and 3),
  memo text,
  updated_at timestamptz not null default now(),
  primary key (user_id, tea_id)
);

create table public.stock_alerts (
  user_id uuid not null references public.users (id) on delete cascade,
  tea_id uuid not null references public.teas (id) on delete cascade,
  sent_at timestamptz not null default now(),
  primary key (user_id, tea_id)
);

-- ---------------------------------------------------------------------------
-- tips・AI
-- ---------------------------------------------------------------------------

create table public.tips (
  id uuid primary key default gen_random_uuid(),
  body text not null check (body <> ''),
  author_type text not null check (author_type in ('admin', 'llm')),
  -- 人がチェック済みのものだけ表示する
  approved boolean not null default false,
  created_at timestamptz not null default now()
);

create table public.ai_usage (
  user_id uuid not null references public.users (id) on delete cascade,
  used_on date not null,
  -- photo_read / recommend_text など。値は shared の ai_quota が決める
  feature text not null check (feature <> ''),
  count int not null default 0 check (count >= 0),
  primary key (user_id, used_on, feature)
);

-- 全ユーザー合計の月の上限を集計する
create index ai_usage_used_on_feature_idx on public.ai_usage (used_on, feature);

create table public.recommendation_cache (
  user_id uuid primary key references public.users (id) on delete cascade,
  generated_on date not null,
  payload jsonb not null
);

-- ---------------------------------------------------------------------------
-- RLS：全テーブルで全拒否
-- ---------------------------------------------------------------------------

alter table public.users enable row level security;
alter table public.user_preferences enable row level security;
alter table public.teas enable row level security;
alter table public.tea_field_sources enable row level security;
alter table public.tea_edits enable row level security;
alter table public.user_tea_notes enable row level security;
alter table public.tea_images enable row level security;
alter table public.tea_feature_vectors enable row level security;
alter table public.inventory_lots enable row level security;
alter table public.brew_logs enable row level security;
alter table public.brew_log_lots enable row level security;
alter table public.ratings enable row level security;
alter table public.stock_alerts enable row level security;
alter table public.tips enable row level security;
alter table public.ai_usage enable row level security;
alter table public.recommendation_cache enable row level security;
