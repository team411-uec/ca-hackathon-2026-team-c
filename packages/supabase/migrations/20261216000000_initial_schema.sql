-- 初回マイグレーション（issue #10）。docs/er.md のテーブルを作る。
-- RLS は全テーブルで全拒否にする（ポリシーを置かない。バックエンドは別ロールで接続する）。

create extension if not exists vector;

create table users (
  id uuid primary key references auth.users (id),
  display_name text,
  push_token text,
  is_admin boolean not null default false,
  created_at timestamptz not null default now()
);
alter table users enable row level security;

create table user_preferences (
  user_id uuid primary key references users (id),
  drink_styles text[],
  astringency int,
  sweetness int,
  aroma int,
  flavor_families text[],
  avoid_caffeine boolean,
  updated_at timestamptz not null default now()
);
alter table user_preferences enable row level security;

create table teas (
  id uuid primary key default gen_random_uuid(),
  owner_user_id uuid references users (id),
  name text not null,
  maker text,
  jan_code text,
  form text not null,
  net_weight_g numeric,
  pieces_per_package int,
  flavor_type text,
  flavor_name text,
  origin_country text,
  origin_region text,
  elevation_m int,
  liquor_color text,
  mouthfeel text,
  rarity int,
  seasonal_flush text,
  has_tips boolean,
  caffeine_mg numeric,
  brew_temp_c int,
  brew_time_sec int,
  leaf_g_per_cup numeric,
  recommended_styles text[],
  tags text[],
  description text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
-- 共有の茶葉（owner_user_id が NULL）は jan_code で一意にする
create unique index teas_shared_jan_code_key on teas (jan_code) where owner_user_id is null;
alter table teas enable row level security;

create table tea_field_sources (
  tea_id uuid not null references teas (id),
  field_name text not null,
  source text not null,
  updated_by uuid references users (id),
  updated_at timestamptz not null default now(),
  primary key (tea_id, field_name)
);
alter table tea_field_sources enable row level security;

create table tea_edits (
  id uuid primary key default gen_random_uuid(),
  tea_id uuid not null references teas (id),
  user_id uuid not null references users (id),
  field_name text not null,
  old_value text,
  new_value text,
  reverted_edit_id uuid references tea_edits (id),
  created_at timestamptz not null default now()
);
alter table tea_edits enable row level security;

create table user_tea_notes (
  user_id uuid not null references users (id),
  tea_id uuid not null references teas (id),
  field_name text not null,
  value text,
  updated_at timestamptz not null default now(),
  primary key (user_id, tea_id, field_name)
);
alter table user_tea_notes enable row level security;

create table tea_images (
  id uuid primary key default gen_random_uuid(),
  tea_id uuid not null references teas (id),
  uploaded_by uuid not null references users (id),
  kind text not null,
  storage_path text not null,
  -- SigLIP 2（vision_model_int8.onnx）の pooler_output の次元数
  embedding vector(768),
  created_at timestamptz not null default now()
);
create index tea_images_embedding_idx on tea_images using hnsw (embedding vector_cosine_ops);
alter table tea_images enable row level security;

create table tea_feature_vectors (
  tea_id uuid primary key references teas (id),
  source_text text,
  -- multilingual-e5-large の次元数
  embedding vector(1024),
  updated_at timestamptz not null default now()
);
create index tea_feature_vectors_embedding_idx
  on tea_feature_vectors using hnsw (embedding vector_cosine_ops);
alter table tea_feature_vectors enable row level security;

create table inventory_lots (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users (id),
  tea_id uuid not null references teas (id),
  total_g numeric,
  remaining_g numeric,
  grams_per_cup numeric,
  total_count int,
  remaining_count int,
  container text,
  purchased_on date,
  opened_on date,
  finished boolean not null default false,
  created_at timestamptz not null default now()
);
alter table inventory_lots enable row level security;

create table brew_logs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users (id),
  tea_id uuid not null references teas (id),
  brewed_at timestamptz not null default now(),
  cups int not null,
  consumed_g numeric,
  consumed_count int,
  canceled_at timestamptz
);
alter table brew_logs enable row level security;

create table brew_log_lots (
  brew_id uuid not null references brew_logs (id),
  lot_id uuid not null references inventory_lots (id),
  consumed_g numeric,
  consumed_count int,
  primary key (brew_id, lot_id)
);
alter table brew_log_lots enable row level security;

create table ratings (
  user_id uuid not null references users (id),
  tea_id uuid not null references teas (id),
  stars int not null,
  memo text,
  updated_at timestamptz not null default now(),
  primary key (user_id, tea_id)
);
alter table ratings enable row level security;

create table tips (
  id uuid primary key default gen_random_uuid(),
  body text not null,
  author_type text not null,
  approved boolean not null default false,
  created_at timestamptz not null default now()
);
alter table tips enable row level security;

create table ai_usage (
  user_id uuid not null references users (id),
  used_on date not null,
  feature text not null,
  count int not null default 0,
  primary key (user_id, used_on, feature)
);
alter table ai_usage enable row level security;

create table recommendation_cache (
  user_id uuid primary key references users (id),
  generated_on date not null,
  payload jsonb not null
);
alter table recommendation_cache enable row level security;

create table stock_alerts (
  user_id uuid not null references users (id),
  tea_id uuid not null references teas (id),
  sent_at timestamptz not null default now(),
  primary key (user_id, tea_id)
);
alter table stock_alerts enable row level security;
