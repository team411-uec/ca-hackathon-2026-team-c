-- 好みの登録を「味の好み：コク・渋み・甘みを各3段階」「好きな香り：8種類から複数選択」に変える（docs/spec.md の「好みの登録」）
-- 香りの強さ（aroma）は好みから外したので消し、コク（body）を足す

alter table public.user_preferences
  add column body int check (body between 1 and 3);

alter table public.user_preferences
  drop column aroma;

-- 好きな香りの選択肢を、docs/er.md の user_preferences の補足にある8種類のキーにする
-- 古いキー（citrus・none）は新しい選択肢にないので、制約を付け替える前に取り除く。何も選ばないときは空の配列
alter table public.user_preferences
  drop constraint user_preferences_flavor_families_check;

update public.user_preferences
set flavor_families = array(
    select f from unnest(flavor_families) as f
    where f = any (array['floral', 'fruity', 'honey', 'green', 'roasty', 'smoky', 'spicy', 'woody'])
  ),
  updated_at = now()
where not flavor_families <@ array['floral', 'fruity', 'honey', 'green', 'roasty', 'smoky', 'spicy', 'woody'];

alter table public.user_preferences
  add constraint user_preferences_flavor_families_check
    check (flavor_families <@ array['floral', 'fruity', 'honey', 'green', 'roasty', 'smoky', 'spicy', 'woody']);
