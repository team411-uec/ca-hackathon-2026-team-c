-- 茶葉の写真を置くバケット。非公開にし、FastAPI が署名付きURLを発行する（docs/architecture.md）
-- 本番にも同じバケットを作るため、config.jsonc ではなくマイグレーションで作る
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('tea-images', 'tea-images', false, 10485760, array['image/jpeg', 'image/png', 'image/heic', 'image/webp'])
on conflict (id) do nothing;
