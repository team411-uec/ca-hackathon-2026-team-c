# デモ用のビルドとデモの手順

対象：デモ用のアプリをビルドして端末に入れる人と、デモを通す人

## TL;DR

- デモ用のアプリは EAS Build で作る。設定は `apps/mobile/eas.json` にあり、プロファイルは3つ
  - `preview`：本番の API と Supabase を使う。Android は APK、iOS は登録した端末に入れる ad hoc
  - `preview-simulator`：`preview` を iOS のシミュレーターで動かす版
  - `preview-mock`：API だけ偽の API（MSW）にする予備。本番の API が落ちても、流れを最後まで見せられる
- 公開してよい値（API の URL、Supabase の URL）は `eas.json` に書き、Supabase の publishable key は EAS の環境変数（`preview`）に入れる
- `eas` のコマンドは `apps/mobile` で流す。最初の1回だけ `eas login` と `eas init` が要り、`eas init` が書き足した `app.json` はコミットする
- デモは「新規で追加 → カメラで登録 → 残量の入力 → ストック → 紅茶を入れる → タイマー」の順に見せる。いまは仮の画面が多く、本番の API で通せるのは「茶葉を探す・手入力 → 残量の入力」まで
- 事前に登録しておく茶葉は、アールグレイ・ダージリン・アッサムの3件を案にする（件数と用意の仕方は `spec.md` の未決事項）

## ビルドのプロファイルと環境変数

`apps/mobile/eas.json` のプロファイルは、次のように分けている。

| プロファイル | API | 配り方 | 使う場面 |
| --- | --- | --- | --- |
| `preview` | 本番（`https://co-chaba-api.hirasaka46.cc`） | Android は APK、iOS は ad hoc | デモの本番 |
| `preview-simulator` | 本番 | iOS シミュレーターの `.app` | Apple の有料アカウントがないときの iOS 確認 |
| `preview-mock` | 偽の API（`EXPO_PUBLIC_API_MOCK=1`） | `preview` と同じ | 本番の API が使えないときの予備、仮の画面を通すとき |

- アプリが読む環境変数は `apps/mobile/.env.example` と同じ4つ
  - `EXPO_PUBLIC_API_URL`・`EXPO_PUBLIC_SUPABASE_URL`・`EXPO_PUBLIC_API_MOCK`：`eas.json` の各プロファイルの `env` に書く
  - `EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY`：EAS の環境変数（環境は `preview`）に入れる。プロファイルの `"environment": "preview"` で読まれる
- 手元の `apps/mobile/.env` はビルドに使われない
  - `.env` は `.gitignore` に入っているので、EAS へのアップロードに含まれない
- `preview-mock` でもログインは本物の Supabase（匿名ログイン）を使う
  - 偽の API に置き換わるのは FastAPI だけなので、Supabase の値は `preview` と同じものが要る
- Node と pnpm の版は、`.prototools`・`mise.toml` と同じ系列（Node 24、pnpm 12）に固定している

`EXPO_PUBLIC_` の値はアプリの中に埋め込まれ、誰でも取り出せる。なので、API キーや service role key は入れない。publishable key は公開してよい鍵だが、本番のプロジェクトを作り直すと変わるので、`eas.json` に書かず EAS の環境変数で差し替えられるようにした。`env` を `extends` で引き継いだときに足し合わされるかは Expo のドキュメントに書かれていないので、`preview-mock` は `preview` を引き継がず、値をすべて書いている。

## 最初の1回だけの準備

`eas` のコマンドは、どれも `apps/mobile` で流す（モノレポでは、アプリのフォルダで流すのが決まり）。`eas-cli` は入れずに `pnpm dlx` で呼ぶ。

1. Expo のアカウントでログインする

   ```bash
   cd apps/mobile
   pnpm dlx eas-cli@latest login
   pnpm dlx eas-cli@latest whoami
   ```

2. EAS のプロジェクトを作り、`app.json` に結び付ける

   ```bash
   pnpm dlx eas-cli@latest init
   ```

   - `app.json` に `extra.eas.projectId`（と、組織で作ったときは `owner`）が書き足される。これはコミットして PR に出す
   - チームの誰かが一度作れば、ほかの人は作らない。2人目からは、そのプロジェクトのメンバーに招待してもらう

3. Supabase の publishable key を EAS の環境変数に入れる

   ```bash
   pnpm dlx eas-cli@latest env:set --name EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY --value <publishable key> --environment preview --visibility plaintext
   pnpm dlx eas-cli@latest env:list --environment preview
   ```

   - publishable key は、Supabase のダッシュボードの Project Settings → API Keys にある `sb_publishable_` で始まる鍵
   - `secret` や service role key と取り違えない

4. 本番の API が動いていることを確かめる（手順は `deploy-oci.md`）

   ```bash
   curl https://co-chaba-api.hirasaka46.cc/health
   ```

   ```bash
   curl https://co-chaba-api.hirasaka46.cc/health/db
   ```

   - それぞれ `{"status":"ok"}` と `{"database":"ok"}` が返れば動いている
   - 本番の Supabase で匿名ログインが有効なこと（`packages/supabase/config.jsonc` の `enable_anonymous_sign_ins`）も、反映済みかをリポジトリのルートで `pnpm exec supabase --workdir packages config diff` を流して確かめる（手順は `packages/supabase/README.md`）
   - 匿名ログインは、本番でも IP ごとに1時間30回まで。会場で同じ回線から何台も入れ直すと当たることがある

## ビルドして端末に入れる

ビルドは Expo のサーバーで動くので、手元に Xcode や Android Studio は要らない。1回のビルドは十数分かかり、無料プランでは順番待ちが入るので、デモの前日までに済ませる。

### Android（APK）

```bash
pnpm dlx eas-cli@latest build --platform android --profile preview
```

- 初回は、署名の鍵（keystore）を EAS に作らせるかを聞かれるので、作らせる
- 終わると、ビルドのページの URL と QR コードが出る。端末のブラウザで開いて APK を入れる
  - 「提供元不明のアプリ」を許可するかを聞かれたら、そのブラウザに許可する
- エミュレーターに入れるときは `pnpm dlx eas-cli@latest build:run --platform android --profile preview --latest` で、そのプロファイルの最新のビルドを入れられる

### iOS の実機（ad hoc）

Apple Developer Program（有料）のアカウントが要る。

1. デモで使う iPhone を登録する

   ```bash
   pnpm dlx eas-cli@latest device:create
   ```

   - 出てきた URL か QR コードを iPhone で開き、プロファイルを入れる
   - 端末を足したら、その後にビルドし直さないと入らない

2. ビルドする

   ```bash
   pnpm dlx eas-cli@latest build --platform ios --profile preview
   ```

   - Apple ID でのログインと、証明書・プロビジョニングプロファイルを EAS に作らせるかを聞かれるので、作らせる
   - 終わったら、ビルドのページを iPhone の Safari で開いて入れる
   - 入れたあと、設定 → プライバシーとセキュリティ → デベロッパモードを オン にする（iOS 16 以降）

Apple のアカウントを作ったばかりか更新したばかりだと、登録した端末に入れられるまで 24〜72 時間かかることがある。なので、iOS の実機で見せるなら、端末の登録は数日前に済ませる。

### iOS シミュレーター

Apple の有料アカウントがなくても作れる。Mac の Xcode のシミュレーターで動かす。

```bash
pnpm dlx eas-cli@latest build --platform ios --profile preview-simulator
```

```bash
pnpm dlx eas-cli@latest build:run --platform ios --profile preview-simulator --latest
```

- シミュレーターにはカメラがないので、カメラで登録は見せられない

### 予備の偽の API 版

本番の API が使えないときに備えて、`preview-mock` も同じ手順で作って入れておく。

```bash
pnpm dlx eas-cli@latest build --platform android --profile preview-mock
```

- `preview` と同じ bundle id なので、1台に入れられるのはどちらか片方だけ。予備は別の端末に入れる
- 偽の API のデータは端末の中だけにあり、アプリを閉じると元に戻る

## 事前に登録しておく茶葉

デモの前に、デモで使う端末のアカウントに茶葉と在庫を入れておく。件数と用意の仕方は `spec.md` の未決事項（「デモ用にあらかじめ登録しておく茶葉の件数と用意方法を決める」）なので、ここに書くのは案で、決まったら直す。

- 茶葉は、偽の API（`apps/mobile/src/mocks/teas.ts`）と同じ3件にする
  - アールグレイ（トワイニング、リーフ、スリランカ、ベルガモット、蒸らし 3 分）
  - ダージリン（リーフ、インド、蒸らし 3 分 30 秒）
  - アッサム（ティーバッグ、インド、蒸らし 4 分）
- 本番の API では、デモの端末で「新規で追加 → 茶葉を探す → 手入力で登録する」から3件を作り、そのまま残量の入力で在庫を足す
  - 手入力の茶葉は、その人だけの茶葉になる。なので、デモで見せる端末のアカウントで作る
  - ティーバッグは個数、リーフは内容量・1杯分の使用量・残りの量を入れる。1杯分の使用量がないと、あとで「紅茶を入れる」が 409 になる
- カメラで登録して JAN コードが一致する流れを見せるには、その JAN コードを持つ共有の茶葉が要る
  - 共有の茶葉はカメラで登録の確定（`POST /registrations/confirm`）でしか作れず、アプリはまだその画面がない。できたら、撮る予定のパッケージを一度登録しておく
- デモの端末は、アプリを入れ直したりログアウトしたりしない
  - ゲスト（匿名ログイン）のままだと、入れ直すと別のアカウントになり、登録した茶葉が見えなくなる

## デモのシナリオ

`screens.md` の流れに沿って、ストックの「新規で追加」から始める。「いま」は、このページを書いた時点（2026年12月）の main の状態で、仮の画面（`PlaceholderScreen`、見出しとリンクだけの画面）のところは、本物の画面ができたら書き直す。

1. アプリを開く
   - 初回は自動でゲストとしてログインする
   - いま：好みの登録は仮の画面で、`GET /v1/me` を呼ばず、好みは登録済みとして扱う。なので、好みの登録は出ずにホームが開く
   - #140（`GET /v1/me` で振り分ける）が入ると、新しいアカウントでは好みの登録が出る。その時点で好みの入力欄ができていないと先に進めないので、デモの端末は事前に好みを登録しておく
2. ホーム（今日のおすすめ）
   - いま：仮の画面。おすすめは出ない
3. 下のタブのストック → 「新規で追加」
   - いま：ストックも新規追加も仮の画面。新規追加にはリンクが3つある
4. カメラで登録
   - 見せたいこと：個包装を撮ると、JAN コードが一致すれば残量の入力に、一致しなければ候補の選択に進む
   - いま：カメラは動かない。仮の画面の「撮る（JAN コードが一致）」「撮る（一致しない）」のリンクで、行き先の画面だけを見せられる。候補の選択と下書きの確認も仮の画面
   - いまのデモでは、代わりに「茶葉を探す」で名前（例「アールグレイ」）を探し、詳細から「ストックに追加」に進む。見つからないときは、茶葉を探す画面の下の「手入力で登録する」から作る
5. 残量の入力
   - いま：本物の画面。ティーバッグは個数、リーフは内容量・1杯分の使用量・残りの量を入れて保存すると、`POST /v1/lots` で在庫が足される
   - 開封日はまだ入れられない（#143）
6. ストック
   - 見せたいこと：茶葉のカードの一覧（残り杯数・劣化注意）
   - いま：一覧は仮の画面で、足した在庫は出ない
7. 紅茶を入れる → 抽出タイマー
   - いま：タイマーは本物の画面だが、本番の API の版では開く入口がない。ストックの仮の画面の「紅茶を入れる（仮）」は、偽の API の版（`preview-mock`）にだけ出る
   - タイマーを見せるときは `preview-mock` の端末に持ち替え、ストックの「紅茶を入れる（仮）」を押す。アールグレイを1杯淹れた記録が付き、蒸らし時間のタイマーが開く
   - 終わったあとの星評価は仮の画面

デモの前の日に、上の流れを本番の API の版と偽の API の版の両方で一度通し、仮の画面の残りを確かめる。仮の画面は並行して作っている途中なので、ビルドし直すたびに「いま」の書いてある段を見直す。

## うまくいかないとき

- 起動するとエラーの画面になる：Supabase の URL か publishable key が違う。`eas env:list --environment preview` で鍵を確かめ、ビルドし直す
- 画面は出るが、保存や検索が失敗する：本番の API が落ちている。`/health` と `/health/db` を確かめ、直らなければ `preview-mock` の端末に持ち替える
- 「紅茶を入れる」で「淹れられませんでした」と出る：在庫が足りないか、1杯分の使用量が入っていない（409）。いまは入口が `preview-mock` にしかないので、偽の API の茶葉の在庫を確かめる
- `eas build` で依存の取得に失敗する：手元で `pnpm install` が通り、`pnpm-lock.yaml` がコミット済みかを確かめる
  - EAS のサーバーではルートの devDependencies（lefthook・Supabase の CLI）も入り、postinstall が走る。最初のビルドのログで、ここで止まっていないかを見る
