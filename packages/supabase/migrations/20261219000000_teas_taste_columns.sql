-- 茶葉ごとのコク・渋み・甘み（1〜3、NULL可）を teas に足す（issue #113）
-- user_preferences の好みと突き合わせられるよう、列名を揃える

alter table public.teas
  add column body int check (body between 1 and 3),
  add column astringency int check (astringency between 1 and 3),
  add column sweetness int check (sweetness between 1 and 3);
