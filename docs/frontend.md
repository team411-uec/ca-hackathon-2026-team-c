# アプリ（フロントエンド）の設計

対象: アプリ（`apps/mobile`）を書く人、AI にアプリを書かせる人

## TL;DR

- 対象は iOS と Android。Web は対象外
- バックエンドのようなヘキサゴナルにはせず、機能（feature）ごとのフォルダに分ける薄い構成にする
- feature はバックエンドのモジュールにそろえて account・registration・catalog・inventory・recommendation の5つにし、担当も feature 単位で分ける
- `src/app/` にはルートだけを置き、画面の中身は `src/features/` に置く
- 他の feature は `index.ts` だけを import する。API は `src/api/`、Supabase は `src/lib/supabase.ts` を通してだけ使う。これらは oxlint で検査する
- サーバーのデータは TanStack Query（openapi-react-query）で持ち、Redux や Zustand は入れない
- フォームは `useState` で書き、フォームのライブラリは入れない。入力のチェックは最小限にして、判定は FastAPI に任せる
- API の型は、バックエンドから書き出してコミットした `openapi.json` から作る
- AI の回数上限や使えないときの応答は、`src/api/errors.ts` で種類の値に直してから画面で分岐する
- 見た目は NativeWind（Tailwind）で書き、共通の部品とテーマは最初に1人が作る
- バックエンドができるまでは MSW の偽の API で開発する
- テストを先に書くのは純粋な関数だけ。画面は手で確かめる

## 構成の考え方

- 在庫を減らす順番、在庫切れ予測、おすすめの点数付けなどのロジックはサーバーに置き、アプリでは計算し直さない
  - アプリは API が返した値を表示する
- アプリが受け持つのは、画面、端末の機能（カメラ・バーコード・位置情報・通知・タイマー）、API の呼び出しの3つ
- バックエンドから持ち込むのは次の2つの考え方だけにする
  - feature の間は公開窓口（`index.ts`）だけでつなぐ（バックエンドの `api.py` にあたる）
  - AI が使えないことを、例外ではなく通常の分岐として扱う

ヘキサゴナルにしないのは、アプリにはドメインロジックがほとんどなく、ポートとアダプタを置いても差し替える相手がないからだ。外部とのつなぎ目は FastAPI と Supabase Auth の2つだけで、どちらも1か所（`src/api/`・`src/lib/supabase.ts`）に閉じ込めれば足りる。一方で、複数人で並行して書くので、「担当がフォルダで分かれ、互いの中身を勝手に触らない」ことはバックエンドと同じく守る。

## ディレクトリ構成

```text
apps/mobile/
  index.ts                       # 入口。偽の API を有効にしてから expo-router/entry を読み込む
  tailwind.config.js             # 色・余白・文字のテーマ（Figma に合わせる）
  .oxlintrc.json                 # import のルール
  .rnstorybook/                  # 端末の Storybook の設定
  .storybook/                    # ブラウザの Storybook の設定
  src/
    app/                         # ルートだけ（expo-router）
    features/
      account/                   # 自動の匿名ログイン、メールアドレスの登録・ログイン、好み、通知の許可
      registration/              # 新規追加から登録の確定まで（茶葉を探す・手入力を含む）
      catalog/                   # 茶葉の詳細・編集・履歴・星評価
      inventory/                 # ストック、在庫の編集、淹れる、タイマー、tips
      recommendation/            # 今日のおすすめ、気分を選んで作り直す
        components/              # 画面と、その feature だけで使う部品
        hooks/                   # API の呼び出し、端末の機能
        logic/                   # 純粋な関数（テストを先に書く）
        index.ts                 # 他の feature とルートに公開するもの
    api/
      openapi.json               # バックエンドから書き出したもの（手で直さない）
      schema.gen.ts              # openapi.json から生成（手で直さない）
      client.ts                  # openapi-fetch と openapi-react-query のクライアント
      errors.ts                  # エラーの応答を種類の値に直す
      invalidation.ts            # 更新したあとに作り直すクエリ
    lib/
      supabase.ts                # supabase-js のクライアント
    storybook/decorators.tsx     # 端末とブラウザの Storybook で共通の装飾
    mocks/
      handlers/<feature>.ts      # 偽の API の応答
      network.ts                 # MSW の設定
    components/ui/               # feature をまたいで使う部品（ボタン・カード・星評価など）
```

- 1つの feature の中では、相対パスで import する
- `logic/` の関数は React・Expo・API を import しない
- `components/ui/` は feature を import しない

## feature と画面・API の対応

| feature | 画面（`screens.md`） | 呼ぶ API（`api.md`） | バックエンドのモジュール |
| --- | --- | --- | --- |
| account | 好みの登録、設定、メールアドレスの登録、メールアドレスでログイン | `/me`、`/me/preferences`、`/me/push-token` | account |
| registration | 新規追加、候補の選択、下書きの確認・修正、個数・残りの割合の入力、茶葉を探す、手入力で新しい茶葉 | `/registrations/*`、`GET /teas?q=`、`POST /teas`、`POST /teas/search-by-image`、`POST /lots` | inventory・catalog |
| catalog | 茶葉の詳細、茶葉情報の編集、星評価（編集履歴は MVP 外） | `/teas/{tea_id}/*`（`brews` を除く） | catalog |
| inventory | ストック、在庫の編集、抽出タイマー | `/lots/*`、`/teas/{tea_id}/brews`、`/brews/*`、`/tips/random` | inventory |
| recommendation | ホーム、気分を選ぶ | `/recommendations` | recommendation |

- 担当は feature 単位で分け、1人が1つ以上の feature を画面から API の呼び出しまで受け持つ
- 他の feature の画面へ移るときは、ルートのパス（`router.push('/teas/123')`）で移り、相手の画面を import しない
- 他の feature の部品を画面に埋め込むときは、相手の `index.ts` から import する
  - 例: registration の「茶葉を探す」の結果に、catalog が公開する茶葉のカードを使う
- feature 同士で循環して import しない

registration を catalog や inventory と分けるのは、デモの中心で最優先の機能なので、1人が撮影から確定までを通して持てるようにするためだ。茶葉を探す画面と手入力で新しい茶葉を作る画面も、新規追加から入る登録の流れの一部なので registration に入れる。

## import のルールと検査

- 他の feature は `@/features/<feature名>` だけを import する
  - `@/features/catalog/components/...` のような奥の import は禁止
- `@supabase/supabase-js` を import してよいのは `src/lib/supabase.ts` だけ
- `openapi-fetch`・`openapi-react-query` を import してよいのは `src/api/` だけ
- `src/app/` 以外から `@/app/...` を import しない
- これらと「ディレクトリ構成」の `logic/`・`components/ui/` の決まりは、`.oxlintrc.json` の `no-restricted-imports` で検査し、`pnpm lint` で落とす
  - feature 同士の循環は検査しないので、レビューで見る

Supabase と API の呼び出しを1か所に閉じ込めるのは、AGENTS.md の「アプリが直接使ってよいのはログイン（Supabase Auth）だけ」を、コードの形でも守るためだ。

## ルートと画面遷移

```text
src/app/
  _layout.tsx                    # Provider と、ログイン状態による振り分け
  index.tsx                      # 「/」で開いたときにホームのタブへ送る
  onboarding.tsx                 # 好みが未登録
  login.tsx                      # メールアドレスでログイン
  timer.tsx                      # 抽出タイマー（全画面）
  (tabs)/
    _layout.tsx                  # NativeTabs（ホーム・ストック・設定）
    home/        _layout.tsx（Stack）, index.tsx, mood.tsx
    stock/       _layout.tsx, index.tsx, [lotId].tsx
      add/       _layout.tsx（登録の流れの状態を持つ）, index.tsx, candidates.tsx, draft.tsx,
                 amount.tsx, search.tsx, manual.tsx
    settings/    _layout.tsx, index.tsx, preferences.tsx, email.tsx
  teas/[teaId]/
    index.tsx, edit.tsx, rate.tsx   # history.tsx は MVP 外
```

- タブごとに Stack を持ち、タブの中の画面遷移はその Stack で行う
  - 新規追加・茶葉を探すは、ストックの Stack に置く（ストック上部の検索ボタンからも `stock/add/search` へ移る）
- 抽出タイマー（`timer.tsx`）は、タブの外のルートの Stack に全画面（`fullScreenModal`）で置く
  - 蒸らし中にタブを押して画面が閉じないように、タブバーを出さない。閉じるのは「取り消し」と、蒸らし完了の「ストックへ戻る」だけにする
  - iOS のスワイプは `gestureEnabled: false` で止める。Android の戻るボタンは止められないので、画面で受け取り、蒸らし中は取り消すかを聞き、蒸らし完了ならストックへ戻る
  - 蒸らし完了のあとは、星評価（`docs/screens.md` の timer → rate）へ進む。星評価の API（#40）ができるまでは、蒸らし完了からストックへ戻る
- 茶葉の詳細（`teas/[teaId]/`）は、タブの外のルートの Stack に置く
  - ホーム・ストック・茶葉を探すのどこからでも開くため
- 気分を選ぶ3ステップは1つのルート（`home/mood.tsx`）にし、ステップは画面の state で持つ
- 好みの登録の画面の中身は account の部品にし、`onboarding.tsx` と `settings/preferences.tsx` の両方から使う

### ログイン状態による振り分け

ルートの `_layout.tsx` で、ログイン状態を次の3つに分け、`Stack.Protected` の `guard` で見せる画面を切り替える。

```mermaid
stateDiagram-v2
  [*] --> loading
  loading --> needsPreferences: 好みが未登録
  loading --> ready: 好みが登録済み
  needsPreferences --> ready: 好みを保存した（PUT /me/preferences）
  ready --> loading: ログアウト・401 が続いた・別のアカウントでログイン
  needsPreferences --> loading: 登録済みのアカウントでログイン
```

- loading: スプラッシュを出したままにする
  - セッションがなければ、自動で匿名ログインする
  - そのあと `GET /me` で好みが登録済みかを見る
  - 匿名ログインか `GET /me` に失敗したとき（通信できないなど）は、もう一度試すボタンを出す
- needsPreferences: `onboarding` と `login` だけを見せる。好みの登録は飛ばせない
- ready: `(tabs)`・`teas/`・`login` を見せる
- メールアドレスでログインしたとき: TanStack Query のキャッシュを消して loading に戻り、`GET /me` からやり直す
- ログアウトしたとき・401 が続いたときは、セッションを消して loading に戻り、新しいゲストとして始める
- 状態は、Supabase のセッションと `GET /me` の結果から純粋な関数で決め、テストを先に書く

NativeTabs には `Tabs.Protected` のような仕組みがないので、タブの中では振り分けず、ルートの Stack でタブごと出し分ける。好みの登録を飛ばせないのは、好みがないとおすすめの質が落ちるうえに、デモの流れを一本にできるからだ。

## 状態の持ち方

- サーバーのデータ（在庫・茶葉・おすすめ・自分の情報）: TanStack Query で持つ
  - クエリのキーは openapi-react-query が API のパスから作るものをそのまま使う
- ログインのセッション: supabase-js が持つ。アプリでは Context で配る
- 登録の流れの途中の状態（analyze の結果、選んだ候補、直した下書き）: `(tabs)/stock/add/_layout.tsx` に置いた Context で持つ。茶葉の詳細の「ストックに追加」からは、茶葉の id を `teaId` で渡して `stock/add/amount` へ直接入る。登録で使う茶葉は `useSelectedTeaId()`（ルートの `teaId`、なければ流れの状態の `selectedTeaId`）で読む
  - 登録を確定したとき、または流れを抜けたときに消える
- それ以外: 各コンポーネントの state で持つ

Redux や Zustand を入れないのは、画面をまたいで持つ状態が「サーバーのデータ」「セッション」「登録の途中」の3つだけで、どれも上の方法で足りるからだ。登録の途中の状態は、写真や候補の一覧を含んで大きいので、ルートのパラメータでは渡さない。

### 更新したあとに作り直すクエリ

更新の API を呼んだあとは、`src/api/invalidation.ts` にまとめた対応に従って、表示に関わるクエリを作り直す。

- 淹れたとき・取り消したとき: `GET /lots`、`GET /teas/{tea_id}`
- 登録を確定したとき・在庫を追加・編集・削除したとき: `GET /lots`、`GET /teas/{tea_id}`
- 茶葉情報を直したとき・戻したとき・自分用メモを保存したとき: `GET /teas/{tea_id}`、`GET /teas/{tea_id}/edits`
- 星評価をしたとき: `GET /teas/{tea_id}`
- 手入力で新しい茶葉を作ったとき: `GET /teas`
- 好みを保存したとき: `GET /me`

クエリのキーは feature ではなく API のパスで決まるので、どの feature の更新でも、相手の feature の中身を import せずに作り直せる。

## フォーム

- フォームになる画面: 下書きの確認・修正、手入力で新しい茶葉、個数・残りの割合の入力、茶葉情報の編集、在庫の編集、好みの登録
- 入力中の値は、画面ごとに `useState` で持つ。フォームのライブラリ（react-hook-form など）は入れない
- 下書きの確認・修正と手入力は、registration の中の同じ入力部品を使う
  - 違いは初期値だけ。下書きは analyze の結果を入れて始め、手入力は空で始める
  - 茶葉情報の編集は、項目ごとに保存先（自分用メモ・みんなの茶葉情報）を選ぶので、この部品を使わず catalog で作る
- アプリで確かめるのは、必須の項目が空でないことと、数値の範囲（個数・残りの割合・1杯分の使用量）だけにする
  - それ以外の判定は FastAPI に任せ、zod などで API と同じ型を書き直さない
  - FastAPI の入力の検証で返る 422 は、「エラーと AI が使えないときの分岐」の `invalid` として扱う

ライブラリを入れないのは、項目が多くても十数個で、入力に応じて項目が増減するような複雑さもないからだ。React Compiler を有効にしているので、Compiler との相性を確かめる手間も省ける。入力のルールの正本はバックエンドに1つだけ置き、アプリと食い違わないようにする。

## API の呼び出し

### 型の作り方

- バックエンドの OpenAPI を `apps/mobile/src/api/openapi.json` に書き出してコミットする
  - `apps/backend` で `uv run python scripts/export_openapi.py` を実行する（DB には接続しない）
  - API を変えた人が、同じ PR で書き出し直す
- `apps/mobile` で `pnpm gen:api` を実行し、openapi-typescript で `schema.gen.ts` を作る
- 型が合わなくなったら、`pnpm exec tsc --noEmit` のエラーで見つける
- 書き出し直し忘れは、CI の backend のジョブで落ちる（`docs/quality.md`）

ファイルにしてコミットするのは、アプリを書く人がバックエンドを起動しなくても型を作れて、API の変更が PR の差分に出るからだ。

### クライアント

- `src/api/client.ts` で openapi-fetch のクライアントを1つ作り、すべての呼び出しで使う
  - 送るたびに、supabase-js のセッションから JWT を取り出して `Authorization: Bearer <JWT>` を付ける
  - 401 が返ったら、セッションを更新して1回だけやり直す。それでも 401 ならログアウトする
- 写真を送る API（`/registrations/analyze`、`/teas/search-by-image`）は multipart で送る

401 ですぐにログアウトしないのは、匿名ログインのユーザーはログアウトすると同じアカウントに戻れず、在庫をすべて失うからだ。

### エラーと AI が使えないときの分岐

- 画面はステータスコードで直接分岐せず、`src/api/errors.ts` の関数で次の種類に直してから分岐する
  - `quota_exceeded`（429）: 「今日はここまで」と表示し、手入力を案内する
  - `ai_unavailable`（503、`fallback: manual`）: 手入力の画面に切り替える
  - `not_shareable`（`PATCH /teas/{tea_id}` の 422）: 自分用メモとして保存するよう案内する
  - `invalid`（入力の検証での 422）: 「入力を確かめてください」と表示する
  - `not_found`（404）: 「見つかりません」と表示して前の画面に戻る
  - `conflict`（409）: 今の状態とぶつかった
    - 淹れるとき: 在庫が足りないときと、1杯分の量が分からないときの2つがある。どちらかを `detail` の英文で分けず、「在庫が足りないか、1杯分の量が決まっていません」と両方を案内して、在庫の編集へ誘う
    - 取り消すとき: もう取り消してあるとみなして画面を閉じる
  - `network`（通信できない）: もう一度試すボタンを出す
  - `unknown`（それ以外）: 汎用のエラー表示を出す
- 全ユーザー合計の月の上限による `ai_disabled: true` は 200 で返るので、エラーではなく応答の値として、使う画面で分岐する
- `errors.ts` は純粋な関数にし、テストを先に書く

AI が使えないことは `api.md` で「アプリの動き」まで決まっている通常の分岐なので、画面ごとにステータスコードを読み解かず、1か所で名前の付いた値にそろえる。

## 端末の機能

- カメラとバーコード: expo-camera で撮影し、プレビュー中に JAN コード（EAN-13）を読めたら analyze に一緒に送る
- 位置情報: expo-location で、おすすめを取るときに現在地を取る
  - 許可されないとき・取れないときは、`lat`・`lon` を付けずに `GET /recommendations` を呼ぶ
- 抽出タイマー:
  - 終わる時刻を持ち、残り時間は `終わる時刻 − 今` で出す（純粋な関数にし、テストを先に書く）
  - 始めるときに、終わる時刻にローカル通知を予約する。取り消したとき・画面を閉じたときは予約を消す
  - 時間を調整したら、自分用メモ（`PUT /teas/{tea_id}/notes`）に保存して次回の初期値にする
  - 「取り消し」は抽出タイマーの画面に置き、`DELETE /brews/{brew_id}` を呼ぶ
- プッシュ通知: 設定の画面で許可を取り、Expo Push のトークンを `PUT /me/push-token` で送る

タイマーを「1秒ごとに1減らす」作りにしないのは、アプリが裏に回ると `setInterval` が止まり、残り時間がずれるからだ。プッシュ通知は Expo Go では受け取れないので、確かめるときは開発ビルドを使う。ローカル通知は Expo Go でも動く。

## 見た目と共通の部品

- NativeWind v4（Tailwind CSS v3）で、`className` でスタイルを書く
  - 入れるときに、Expo SDK 58・react-native-reanimated 4.7 で動くか確かめる
- 色・余白・文字の大きさは `tailwind.config.js` のテーマに Figma の値を入れ、画面に色の値を直接書かない
- ライトモードだけを作る
- 共通の部品（ボタン・カード・星評価・入力欄・空の表示・読み込み中の表示）は、各 feature を書き始める前に1人が `components/ui/` に作る
  - 2つ目の feature で使うと分かった部品は、`components/ui/` に移す
- 画面を作るまでは `components/ui/placeholder-screen.tsx` で仮の表示を出す。全部の画面を作ったら消す

NativeWind の最新の安定版は v4（Tailwind CSS v3）で、v5 は2026年12月の時点でまだ RC なので v4 を使う。

## バックエンドができる前の開発（偽の API）

- `@msw/react-native` と openapi-msw で、`openapi.json` の型に合った偽の応答を返す
  - 応答は `src/mocks/handlers/<feature>.ts` に、feature の担当者が書く
- 環境変数 `EXPO_PUBLIC_API_MOCK=1` のときだけ、入口（`index.ts`）で偽の API を有効にしてから `expo-router/entry` を読み込む
  - `package.json` の `main` を `index.ts` に変える
- 429・503・`ai_disabled` の応答も用意し、AI が使えないときの画面を本物の上限に達する前に確かめる

## テスト

- テストを先に書くのは、純粋な関数だけにする
  - 各 feature の `logic/`、`src/api/errors.ts`、ログイン状態の振り分け、タイマーの残り時間
  - Jest（jest-expo）で、関数の隣に `*.test.ts` を置く
- 画面は、シミュレーターか実機で手で確かめる
- `quality.md` の test / implement のフェーズ切り替えは、アプリには使わない
- 作業を終える前に、`apps/mobile` で `pnpm lint`・`pnpm exec tsc --noEmit`・`pnpm test` を通す

画面のテストを書かないのは、画面の多くは API の値を並べるだけで、ハッカソンの期間では書く手間に見合わないからだ。

## Storybook

- 同じ story を、端末とブラウザの両方で見る
  - 端末: `pnpm storybook` で、アプリの代わりに Storybook が開く（`@storybook/react-native`。設定は `.rnstorybook/`）
  - ブラウザ: `pnpm storybook:web` で http://localhost:6006 に開く（`@storybook/react-native-web-vite`。設定は `.storybook/`）
- story は部品の隣に `<部品名>.stories.tsx` として置き、`Meta`・`StoryObj` は `@storybook/react-native` から import する
- story を書くのは、表示する値と操作を props で受け取る部品だけにする
  - API・ルーター・Supabase を使う画面や hook には書かない
- すべての story に付ける装飾は `src/storybook/decorators.tsx` に置き、両方の preview から使う
- `.rnstorybook/storybook.requires.ts` は自動で作られるファイルで、コミットする
  - `.rnstorybook/main.ts` の `stories` を変えたら、`pnpm exec sb-rn-get-stories` で作り直す
- 端末の Storybook は、軽い UI（`@storybook/react-native-ui-lite`）で動かす

端末では iOS・Android での見た目そのものを確かめ、ブラウザでは Figma と並べて見比べる。props で受け取る部品だけにするのは、ブラウザ（react-native-web）ではネイティブだけの機能（NativeTabs・カメラなど）が動かず、API やルーターを story ごとに用意する手間も省けるからだ。軽い UI にするのは、通常の UI が要求する @gorhom/bottom-sheet などを入れずに済むからだ。`storybook.requires.ts` をコミットするのは、Storybook を起動していない CI でも型チェックを通すためだ。

## 環境変数（アプリ）

`apps/mobile/.env.example` を `.env` にコピーして使う。

- `EXPO_PUBLIC_API_URL`: FastAPI の URL
- `EXPO_PUBLIC_SUPABASE_URL`: Supabase のプロジェクトの URL
- `EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY`: Supabase の publishable key
- `EXPO_PUBLIC_API_MOCK`: `1` のとき偽の API を使う

`EXPO_PUBLIC_` で始まる変数はアプリに埋め込まれ、誰でも読み出せる。なので、ここには公開してよい値だけを入れ、AI や Yahoo! の API キーは入れない。

## 使うライブラリ

| 役割 | 使うもの | 補足 |
| --- | --- | --- |
| 画面遷移 | expo-router | 導入済み。タブは NativeTabs |
| ログイン | @supabase/supabase-js | セッションは AsyncStorage に保存する（Supabase の Expo 向けガイドどおり） |
| API の型 | openapi-typescript | `openapi.json` から `schema.gen.ts` を作る |
| API の呼び出し | openapi-fetch・openapi-react-query（TanStack Query） | |
| 見た目 | NativeWind v4・Tailwind CSS v3 | NativeWind が使う react-native-css-interop も直接入れる（pnpm では入れないと解決できない） |
| カメラ・バーコード | expo-camera | |
| 位置情報 | expo-location | |
| 通知 | expo-notifications | プッシュは開発ビルドで確かめる |
| 偽の API | msw・@msw/react-native・openapi-msw | 開発中だけ使う |
| テスト・静的チェック | Jest（jest-expo）・oxlint・oxfmt・TypeScript | 導入済み |
| 部品の確認 | storybook・@storybook/react-native・@storybook/react-native-ui-lite・@storybook/react-native-web-vite・vite | 開発中だけ使う |

ライブラリは `pnpm exec expo install <package>` で入れ、SDK 58 に合う版にそろえる。
