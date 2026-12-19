# バックエンドの設計

対象: バックエンド（`apps/backend`）を書く人、AI にバックエンドを書かせる人

## TL;DR

- ヘキサゴナルアーキテクチャ（ポート＆アダプタ）をベースにする
- 機能ごとに4つのモジュール（catalog・inventory・recommendation・account）に分ける。モジュールの間は公開窓口（`api.py`）だけでつなぐ、軽いモジュラーモノリスにする
- ドメインは `dataclass` と純粋な関数、ポートは `typing.Protocol` で書く。Pydantic は入口のアダプタだけで使う
- DB アクセスは psycopg 3 の生 SQL（非同期）。ORM（SQLModel・SQLAlchemy）は使わない
- 依存は `main.py` で手で組み立て、`app.state` 経由で入口に渡す。DI コンテナは使わない
- 依存のルールは import-linter で CI にかける
- 分担は層ではなくモジュール（機能）で切る

## 依存の向き

```mermaid
flowchart LR
  subgraph inbound["入口のアダプタ"]
    http["HTTP ルーター<br/>（Pydantic のスキーマ）"]
    jobs["内部 API<br/>（定期実行から呼ぶ）"]
  end
  subgraph inner["内側"]
    app["application<br/>ユースケースの関数"]
    domain["domain<br/>dataclass・純粋な関数"]
    ports["ports.py<br/>Protocol"]
  end
  subgraph outbound["出口のアダプタ"]
    repo["repository<br/>（psycopg の SQL）"]
    ext["AI Engine・Yahoo!・SigLIP 2<br/>Open-Meteo・Expo Push・Storage"]
  end
  main["main.py<br/>組み立て"]

  http --> app
  jobs --> app
  app --> domain
  app --> ports
  repo -. 実装する .-> ports
  ext -. 実装する .-> ports
  main --> http
  main --> repo
  main --> ext
```

- `domain/` は標準ライブラリだけを import する
  - FastAPI・Pydantic・psycopg・httpx を import しない
- `application/` は、同じモジュールの `domain/` と `ports.py`、他のモジュールの `api.py`、`shared/` だけを import する
  - FastAPI・Pydantic・psycopg・httpx は直接 import しない。DB の接続を他のモジュールに渡すときは、`shared/db.py` の `Connection` 型を使う
- `adapters/` はライブラリを import してよい
  - 入口のアダプタは `application/` を呼ぶ。出口のアダプタを直接呼ばない
  - 出口のアダプタは `ports.py` の Protocol を満たすように書く。Protocol は継承しなくてよい
- `main.py` だけが、出口のアダプタを作ってユースケースに渡す
  - FastAPI の `Depends` で、組み立てたものをルーターに渡す
- 単純な CRUD（好みの保存、星評価など）でも、`application/` に薄い関数を1つ置き、入口から出口を直接呼ばない
- これらのルールと、次の「モジュールと担当範囲」の import のルールは、import-linter で検査する（`pyproject.toml` の `[tool.importlinter]`、`uv run lint-imports`）

依存の向きを「外側 → 内側」の一方向にそろえるのは、外部サービスを差し替えやすくするためだ。このアプリは外部とのつなぎ目が7つ以上あり、しかも「Qwen3-VL が使えなくなったら手入力にする」「月の AI の上限に達したら AI を止める」「テストでは偽物を使う」のように、差し替えが仕様の中にすでにある。ポートを決めておけば、これらはどれも `main.py` で渡すアダプタを替えるだけで済む。単純な CRUD にも薄い関数を置くのは、「入口は application だけを呼ぶ」という1つのルールで済ませ、例外を覚えなくてよいようにするためだ。

ほかの構成は、次の理由で選ばなかった。クリーン・オニオン・ヘキサゴナルは「ドメインを中心に置き、外側が内側に依存する」点では同じで、違うのは内側をどこまで細かく分けるかだけだ。このアプリは外部とのつなぎ目が多く、ドメインロジック（在庫を減らす順番、在庫切れ予測、おすすめの点数付け、共有で直せる項目の判定）は薄いので、内側を分けずにつなぎ目を1か所に並べるヘキサゴナルが一番合う。クリーンはユースケースごとに入力・出力のポートや Presenter まで作るので、この規模では書く量が多すぎる。オニオンはドメインをモデルとサービスの2層に分けるが、このアプリのドメインはそこまで厚くない。レイヤード（controller → service → repository）は依存の向きを逆転させないので外部を差し替えにくく、並列開発のしやすさも境界の約束を先に決めれば変わらないので、乗り換える理由にならなかった。

## ディレクトリ構成

```text
apps/backend/
  src/server/
    main.py                  # FastAPI の起動と、アダプタの組み立て
    config.py                # 設定値（pydantic-settings）
    shared/                  # どのモジュールからも使うもの
      db.py                  # 接続プールとトランザクション
      auth.py                # JWT の署名・claim 検証、認証済みユーザーIDの取り出し
      ai_quota.py            # AI の回数上限の判定（純粋な関数）と、確認して記録する AiQuota
      pg_ai_usage.py         # ai_usage を読み書きする PostgreSQL アダプタ（AiQuota が使う）
      ai_client.py           # AI Engine への接続（openai SDK）
    modules/
      catalog/
        api.py               # 他のモジュールに公開する関数
        domain/              # dataclass と純粋な関数
        application/         # ユースケースごとの関数
        ports.py             # このモジュールが外に求める Protocol
        adapters/
          inbound/           # HTTP ルーター（http.py）、内部 API
          outbound/          # repository、外部サービスのクライアント
      inventory/             # 中身は catalog と同じ形
      recommendation/
      account/
  tests/
    fakes/                   # ポートの偽物（モジュールをまたいで使い回す）
    unit/<モジュール名>/      # domain と application のテスト
    integration/<モジュール名>/  # 出口のアダプタ（repository）のテスト
```

- 1つのユースケースにつき、`application/` に1つのファイルを置く
  - 例: `inventory/application/register_by_photo.py`、`inventory/application/brew_tea.py`
  - ユースケースの名前は `usecases.md` と、処理の流れは `sequences.md` の図とそろえる
- ポートの名前は「何をしてほしいか」で付け、外部サービスの名前を入れない
  - 例: `VisionReader`（写真を読み取る）、`ProductLookup`（JAN コードで商品を引く）
  - アダプタの名前に外部サービスの名前を入れる。例: `SakuraVisionReader`、`YahooProductLookup`

ユースケースを1ファイルにするのは、`sequences.md` の図1枚がコードの1ファイルにあたるようにして、資料とコードを行き来しやすくするためだ。クリーンアーキテクチャのように、ユースケースごとに入力・出力のポートや Presenter までは作らない。

## モジュールと担当範囲

| モジュール | 受け持つユースケース | 書き込むテーブル | API（api.md） |
| --- | --- | --- | --- |
| catalog | 名前・写真で茶葉を探す、手入力で茶葉を作る、みんなの茶葉情報を直す・戻す、自分用メモ、星評価、登録後の情報の補完 | teas、tea_field_sources、tea_edits、user_tea_notes、tea_images、tea_feature_vectors、ratings | 茶葉 |
| inventory | 写真から登録する、在庫の追加・編集・削除、紅茶を入れる・取り消す、tips、在庫切れの通知 | inventory_lots、brew_logs、brew_log_lots、tips、stock_alerts | 登録、在庫、淹れる、`/admin/tips`、`/internal/jobs/stock-alerts` |
| recommendation | 今日のおすすめ、条件を伝えて提案し直す | recommendation_cache | リコメンド |
| account | ログイン後のユーザー作成、好み、通知トークン | users、user_preferences | ユーザー・好み |
| shared | AI の回数上限 | ai_usage | なし |

- 書き込みは、そのテーブルを持つモジュールだけが行う
- 読み取りは、他のモジュールのテーブルを SQL で直接読んでよい
  - 例: recommendation は teas・inventory_lots・ratings・brew_logs・user_preferences をまとめて読む
- 他のモジュールの処理を使うときは、相手の `api.py` の関数を呼ぶ
  - 相手の `domain/`・`application/`・`adapters/` は import しない
- 複数のモジュールにまたがって書き込む処理は、`shared/db.py` のトランザクションを相手の `api.py` に渡して、1回で確定する
  - 例: 写真から登録（inventory）は、同じトランザクションで catalog の `api.py` を呼んで teas・tea_images・tea_edits に書き、自分で inventory_lots に書く
- `shared/` はどのモジュールも import しない
- モジュール同士で循環して import しない

厳密なモジュラーモノリス（他のモジュールのテーブルは読み取りも公開関数を通す）にはしない。teas と inventory_lots はほぼすべての機能が読むので、読み取りまで公開関数に通すと、おすすめの集計のように pgvector の1つのクエリで済む処理が、何度もの呼び出しに分かれてしまう。将来サービスを分けたり、大人数で開発したりする予定もないので、厳密に分ける利点がない。一方で「担当がフォルダで分かれ、互いの中身を勝手に触らない」ことは複数人の並列開発に効くので、書き込みと import のルールだけを決めた。

## 分担の切り方

- 1つのモジュールは1人が、入口から DB まで担当する
  - 1人が複数のモジュールを持ってもよい。誰がどれを持つかは資料に書かず、進み具合を見て入れ替える
- モジュールの間の約束は、先に `api.py` の関数の形（引数と戻り値の型）だけを書いて決める
  - 中身ができるまでは、相手は `tests/fakes/` の偽物で開発を進める
- アプリとの約束は OpenAPI（`api.md` と FastAPI の `/openapi.json`）、DB との約束はマイグレーション（`packages/supabase`）で決める

層ごと（ルーター担当・DB 担当など）に分けると、どの機能も全員の作業を待つことになり、かえって詰まる。並列に進められるかどうかは、アーキテクチャの種類よりも、境界の約束を先に決めておくかどうかで決まる。

## ポートとアダプタ

外部とのつなぎ目と、そのポートの例。名前は仮で、実装するときに決める。

| つなぎ目 | ポート（例） | 本番のアダプタ | 使うモジュール |
| --- | --- | --- | --- |
| DB | `TeaRepository`、`LotRepository` など | psycopg 3 の SQL | すべて |
| 写真の保存 | `ImageStorage` | Supabase Storage | catalog |
| パッケージ写真の読み取り | `VisionReader` | AI Engine の Qwen3-VL | inventory |
| JAN コードで商品を引く | `ProductLookup` | Yahoo!ショッピング | inventory |
| 個包装写真の埋め込み | `ImageEmbedder` | SigLIP 2（onnxruntime） | catalog |
| 説明文の埋め込み | `TextEmbedder` | AI Engine の multilingual-e5-large | catalog |
| 情報の補完・おすすめの文章 | `TeaInfoCompleter`、`RecommendationWriter` | AI Engine のチャットモデル | catalog、recommendation |
| 気温 | `WeatherProvider` | Open-Meteo | recommendation |
| プッシュ通知 | `PushSender` | Expo Push | inventory |
| 今日の日付 | `Clock` | システムの時計 | inventory、recommendation |

- ポートは、それを使うモジュールの `ports.py` に置く
  - 同じ外部サービスを複数のモジュールが使うときも、ポートはモジュールごとに必要な形で定義する
  - 外部サービスへの接続（SDK のクライアントを作る、AI の回数上限を確かめる）は `shared/` に置き、各モジュールのアダプタがそれを使う
- AI を使うアダプタは、呼ぶ前に `shared/ai_quota.py` で回数上限を確かめる
  - 機能（`AiFeature`）ごとに `AiQuota.consume(user_id, feature, today)` を呼び、`allowed` のときだけ AI を呼ぶ。`allowed` なら、そのときに1回分を記録する
  - 記録はリクエストのトランザクションが commit されたときに確定する。AI の失敗が例外のまま HTTP の入口まで届くと rollback で記録も消えるので、失敗はユースケースの中で戻り値（例：`fallback: manual`）に変える（呼んだ結果が失敗でも1回と数えるため）
  - 1人1日の上限：今日のおすすめ（`recommend_today`）1回、提案し直し（`recommend_refresh`）1回、写真の読み取り（`photo_read`）8回。登録後の情報補完（`tea_completion`）と説明文の埋め込み（`text_embedding`）には1日の上限はない
  - 全ユーザー合計の月の上限：チャット（`recommend_today`・`recommend_refresh`・`photo_read`・`tea_completion`）2,700回、埋め込み（`text_embedding`）9,000回。月は日本時間の暦の月（1日〜月末）で区切る
  - 月の上限に達していれば、1日の上限より先に `monthly_limit` を返す（その月は AI を止めるので、「明日また」ではなく手入力などへの切り替えを案内する）
  - `daily_limit` は 429、`monthly_limit` は各機能の止めたときの動き（spec.md の「さくらのAI Engineの制約と対応」。HTTP の返し方は api.md のエラーの表の 200 と `ai_disabled: true`）にする
  - 1日の上限は、同じ人・同じ機能・同じ日の判定をロック（`pg_advisory_xact_lock`）で1本ずつにして守る。同じ人が同じ機能を同時に使うと、2本目は1本目のトランザクションが終わるまで待つ
  - 月の上限は全ユーザーの合計なので、同時に AI を呼んでいる本数ぶん超えることがある。上限を無償枠の9割にしている余裕で吸収する
- AI が使えないとき（上限に達した、応答が壊れていた、時間切れ、モデルが終了した）は、ユースケースが「使えない」ことを戻り値で返し、手入力の案内に切り替える
  - アダプタは、時間切れ・モデルの提供終了などの技術的な失敗をドメインの例外（写真の読み取りなら `PhotoReadingUnavailable`）で知らせる。ユースケースは、応答が壊れていたとき（`InvalidPhotoReadingResponse`）と同じく、それを受けて `fallback: manual` の結果にする
  - 応答の形は、ユースケースが用途ごとに決めたキーと型で確かめる。domain と application は Pydantic を使わないので、`json.loads` と `match` で確かめる。モデルが JSON をコードブロック（```` ```json ````）で囲んで返しても、中の JSON を読む
  - `shared/ai_client.py` は応答を待つ時間に上限（60秒以内）を付け、SDK の自動の再試行はしない。ユーザーが待っている間に呼ぶので、失敗したらすぐ手入力に切り替える
- 日付を使う処理（在庫切れ予測、1日1回のおすすめ）は `Clock` から今日の日付を受け取る

「使えない」を例外ではなく戻り値で返すのは、spec.md で使えないときの動きが決まっていて、通常の分岐の1つだからだ。`Clock` までポートにするのは、在庫切れ予測や「1日1回」の判定を、日付を固定してテストするためだ。

## 組み立て方

```python
# modules/catalog/ports.py
class TeaRepository(Protocol):
    async def find_by_jan(self, jan_code: str) -> Tea | None: ...


@dataclass(frozen=True)
class CatalogAdapters:
    teas: Callable[[Connection], TeaRepository]  # DB を使うものは「接続 → アダプタ」の関数
    image_embedder: ImageEmbedder                # DB を使わないものはそのまま


# main.py
app.state.catalog = CatalogAdapters(teas=PgTeaRepository, image_embedder=SiglipEmbedder())


# modules/catalog/adapters/inbound/http.py
@router.get("/teas/{tea_id}")
async def get_tea(tea_id: UUID, db: Db, adapters: Adapters) -> TeaResponse:
    tea = await show_tea(tea_id, teas=adapters.teas(db))
    return TeaResponse.from_domain(tea)
```

- `main.py` が、モジュールごとのアダプタの一式（`ports.py` の `<モジュール名>Adapters`）を作り、`app.state` に入れる
- 入口のアダプタは、`http.py` の `Adapters` 型でアダプタの一式を受け取る
- DB を使うアダプタは、リクエストの接続（`shared/db.py` の `Db`）から作る
  - 一式には「接続を受け取ってアダプタを返す関数」を入れる。クラスをそのまま入れてよい
- ユースケースの関数は、必要なポートだけを引数で受け取る。アダプタの一式は受け取らない
- 1つのリクエストは1つのトランザクションになる
  - `Db` の接続は、リクエストが正常に終われば commit、例外で終われば rollback される
  - 他のモジュールの `api.py` で書き込むときは、同じ接続を渡す
- テストでは、`app.state.<モジュール名>` を偽物の一式に差し替える

### account の users repository を差し替える

`GET /me` のユースケースは `UserRepository` の `get_or_create_user(user_id)` だけを使います。今のPostgreSQL実装は `PgUserRepository` で、HTTP入口はリクエストの `Db` 接続から `adapters.users(connection)` を作ってユースケースへ渡します。

repositoryを別実装に替えるときは、同じ `get_or_create_user(UUID) -> User` を実装し、`main.py` の組み立てを変更します。

```python
# 現在
app.state.account = AccountAdapters(users=PgUserRepository)

# 同じ Connection 契約を使う別実装に替える場合
app.state.account = AccountAdapters(users=AlternativeUserRepository)
```

ユニットテストではDB接続の代わりに偽repositoryをユースケースへ渡せます。別のDB接続型へ変更する場合は、repositoryの差し替えだけでは足りません。`Db` の接続依存関数と `AccountAdapters.users` のfactory型も合わせて変更し、実DBの統合テストを追加します。現在のSQLは #10 の users migration に合わせてあり、初回作成と再呼び出し時の重複防止を `tests/integration/account/` で確認します。

ユースケースに一式ではなく必要なポートだけを渡すのは、テストで用意する偽物を最小にし、関数の引数を見ればどの外部に触るかが分かるようにするためだ。DB のアダプタを接続ごとに作るのは、1つのリクエストの中の書き込みを、モジュールをまたいでも1つのトランザクションにまとめるためだ。

## 技術スタック

| 役割 | 使うもの | 補足 |
| --- | --- | --- |
| HTTP の入口 | FastAPI＋Pydantic v2 | Pydantic は入口のアダプタのスキーマだけで使う |
| ドメインの型 | 標準の `dataclass` | ドメインをライブラリから切り離す |
| ポート | 標準の `typing.Protocol` | テスト用の偽物を作りやすい |
| DB アクセス | psycopg 3（非同期）＋psycopg_pool | ルーターは `async def` にそろえる。プールは最初に DB を使うときに作る |
| ベクトル型 | pgvector-python | 非同期の接続には `register_vector_async` で型を登録する |
| マイグレーション | Supabase CLI | `packages/supabase` で管理する |
| 設定 | pydantic-settings | 導入済み |
| JWT の検証 | PyJWT（`PyJWKClient`） | Supabase の公開鍵（JWKS）で手元で検証する |
| 外部 API | httpx（`AsyncClient`） | Yahoo!・Open-Meteo・Expo Push |
| AI Engine | openai の公式 SDK | `base_url` を AI Engine に向ける（OpenAI 互換） |
| 画像埋め込み | SigLIP 2 を ONNX に書き出し、onnxruntime（CPU）で動かす | 本番のイメージに PyTorch を入れない |
| 登録後の後処理 | FastAPI の BackgroundTasks | 情報の補完に使う |
| 定期実行 | VM の systemd timer | 内部 API を呼ぶ（`deploy/systemd/`） |
| テスト・静的チェック | pytest・Hypothesis・ruff・ty・import-linter | 詳しくは `quality.md` |

使わないもの:

- ORM（SQLModel・SQLAlchemy）
- Alembic
- DI コンテナ
- Celery・Redis などのキュー

ORM を使わないのは、ヘキサゴナルの考え方と合わないうえに、利点がほとんど残らないからだ。SQLModel の売りは「DB のテーブル・API の入出力・ドメインのモデルを1つのクラスで兼ねられる」ことで、これらを分けるヘキサゴナルでは使う理由がなくなる。スキーマは Supabase のマイグレーションで管理していて、pgvector・部分ユニーク制約・`text[]` も使うので、ORM にスキーマを作らせる利点もない。クエリは30個前後で、pgvector の類似検索のような SQL らしいものが多いので、repository の中に SQL を手で書くほうが素直だ。psycopg はすでに依存に入っている。キューと DI コンテナは、この規模では BackgroundTasks・systemd timer と `main.py` での手組みで足りる。
