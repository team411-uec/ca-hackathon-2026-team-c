# 品質管理

対象: バックエンド（`apps/backend`）を書く人と、AI（Claude Code・Codex）にバックエンドを書かせる人

## TL;DR

- バックエンドは「人が受け入れ条件を書く → AI がテストを書く → 人がテストをレビューする → AI が実装する」の順で進める
- テストを書く段階と実装する段階を `.claude/phase` で切り替え、AI（Claude Code・Codex）が触れるファイルをフックで制限する
- AI がバックエンドを変えたら、ruff・ty・lint-imports・pytest が通るまで作業を終わらせない。テストを書くフェーズでは、逆にテストが失敗する（Red）まで終わらせない
- テストは同じブランチにコミットしてから実装する。テストだけの状態では push しない
- 関門を外す抜け道は、人だけが使える形で用意する。CI には抜け道を作らない
- 型は ty、lint と整形は ruff で、警告でも CI を落とす
- テストは単体（DB なし）、統合（実際の DB）、性質ベース（Hypothesis）の3種類

## 進め方

1. 人が受け入れ条件を書く
   - 仕様に関わるものは `docs/` に書く
   - 小さな変更なら Issue や PR の説明でよい
2. 作業ブランチで `echo test > .claude/phase` にして、AI にテストを書かせる
   - 例を使うテストと、Hypothesis の性質ベーステストの両方を書かせる
   - まだない関数は `from server.xxx import 関数名` の形で import する。この形の import が解決できないことは、このフェーズでは見逃す
   - テストが失敗する（Red）状態で作業が終わる
3. 人がテストをレビューして、同じブランチにコミットする
   - まだ push しない。テストが落ちる状態なので、lefthook の pre-push と CI が通らないため
   - 実装の前に別の人にテストを見てもらいたいときは、`LEFTHOOK=0 git push` で push し、ドラフトの PR にする。CI が落ちるのは想定どおり
4. `echo implement > .claude/phase` にして、AI に実装させる
   - テストと `docs/` は編集できない
   - 全チェックが通るまで作業は終わらない
5. push して PR を出し、CI が通ったらレビューしてマージする

実装する段階のテストは、AI にとって動かせないゴールにする。AI はテストが通らないとき、実装ではなくテストのほうを直して通そうとすることがあるので、テストを書く人（段階）と実装する人（段階）を分ける。そのため、テストのレビューは人が必ず行う。AI が書いたテストは、実装の都合に合わせた甘いものになりやすいからだ。

## 作業フェーズの切り替え

- フェーズは、リポジトリ直下の `.claude/phase` に1語で書く
  - `test`: `apps/backend/src/` を編集できない
  - `implement`: `apps/backend/tests/` と `docs/` を編集できない
  - ファイルがない、または空: 制限しない
- `.claude/phase` は git で管理しない（`.gitignore` 済み）
  - 人ごと・ブランチごとに違うので
- フェーズを切り替えるのは人だけ
  - 例: `echo implement > .claude/phase`、解除は `rm .claude/phase`

## AI のフック（Claude Code・Codex）

スクリプトは `.claude/hooks/` にあり、Claude Code と Codex で共有する。チームで共有するので、どれもコミットする。

- Claude Code: `.claude/settings.json` から呼ぶ
- Codex: `.codex/hooks.json` から呼ぶ
  - 初めて使うときと、フックが変わったときは、Codex の `/hooks` で中身を確かめて信頼する。信頼しないとフックは動かない
  - Codex には Claude Code のようにリポジトリの場所を渡す変数がないので、スクリプトは作業ディレクトリから git のルートを探す
  - Codex のファイル編集（`apply_patch`）は、パッチに書かれたファイルで判定する
  - Codex の実物ではまだ試していない（Codex と同じ形の入力を流して確かめただけ）

- 編集の前（PreToolUse、`guard_phase.py`）: フェーズに合わないファイルの編集を止める
  - `.claude/hooks/`・`.claude/settings.json`・`.claude/settings.local.json`・`.claude/phase`・`.codex/` は、フェーズに関係なく編集を止める
  - ホームにある Claude Code と Codex の設定（`~/.claude/settings.json`・`~/.claude/settings.local.json`・`~/.codex/config.toml`・`~/.codex/hooks.json`・`~/.codex/requirements.toml`）も止める。どれもフックを止められるため
  - Bash は、コマンドの書き込み先だけを見て、上と同じルールで止める
    - 書き込み先として見るもの: `>`・`>>` のリダイレクト先、`rm`・`mv`・`tee`・`touch` などの対象、`cp` のコピー先、`sed -i` の対象、`git checkout`・`git restore` などに渡したパス
    - 途中の `cd` は追う（例: `cd apps/backend && sed -i ... tests/x.py` は止める）
    - 読むだけのコマンド、`2>&1`・`2>/dev/null`、ヒアドキュメントの本文の中の `>` では止めない
  - フック自体が失敗したときは、黙って通さずに止める
- 編集の後（PostToolUse、`check_python_file.py`）: 編集した `apps/backend` の `.py` に ruff check・ruff format --check・ty check をかける
  - 対象は Claude Code の Edit・Write と、Codex の `apply_patch` で編集したファイル。シェルで書いたファイルにはかからないので、作業を終える前のチェックで拾う
  - 問題があれば、その結果を Claude に返して直させる
  - テストを書くフェーズでは、ty の `import-not-found`・`missing-module-member`（まだない import）を見逃す
- 作業を終える前（Stop、`backend_gate.py`）: ブランチの分岐元（`origin/main`）から `apps/backend` に変更があれば、チェックを全部流す
  - 途中でコミットしていても、分岐元との差分で判定する
  - テストを書くフェーズでは、lint と型が通り、テストが失敗する（Red）ことを求める。テストがすべて通る、または 0 件なら止める
  - それ以外では、ruff・ty・lint-imports・pytest がすべて通ることを求める。テストが 0 件なら止める
  - 落ちたら作業を終わらせず、結果を Claude に返す
  - 前回通ったときから何も変わっていなければ、流し直さない
  - 同じ会話で3回続けて落ちたら、終了を許す。直せない状態で無限に続けさせないため。その場合も CI で止まる
- worktree（Claude Code の `.claude/worktrees/` の下など）で作業しているときは、その worktree を基準にパスを判定する
  - フェーズは worktree の `.claude/phase` を見て、なければ元のリポジトリのものを使う。worktree がリポジトリの外にあっても同じ

ただし、フックは「うっかり」を防ぐもので、抜け道はある。Bash で Python などのスクリプトを書いて実行したり、`git apply` でパッチを当てたりすれば、保護したファイルも書き換えられる。Codex のドキュメントも、フックは完全な強制の手段ではないとしている。なので、最後の砦は CI と人のレビューで、PR の差分に `apps/backend/tests/` や `.claude/`・`.codex/` が入っていたら理由を確かめる。

フックは `uv run --python 3.14` で Python 3.14 を使って動かす。古い Python が選ばれると、スクリプトが途中で落ちて、制限が黙って効かなくなることがあるからだ。`uv` が入っていれば macOS・Linux で動く。Windows ネイティブでは試していない。

## 関門を外す抜け道

関門がかえって作業を止めるとき（フックの不具合、フック自体を AI に直させたいとき、急ぎの修正など）は、人が次の方法で外す。

- フェーズの制限を外す: `rm .claude/phase`
  - 設定ファイルの保護と、作業を終える前のチェックは残る
- Claude Code のフックを全部止める: `.claude/settings.local.json` に `{"disableAllHooks": true}` を書く
  - このファイルは git で管理しない（`.gitignore` 済み）ので、自分の手元だけに効く
  - Claude Code は設定の変更をすぐ読み込むので、再起動はいらない
  - 用が済んだら、その行を消して元に戻す
- Codex のフックを止める: `~/.codex/config.toml` に `[features]` と `hooks = false` を書く。または `/hooks` で個別に無効にする
  - 用が済んだら元に戻す
- git のフックを飛ばす: `LEFTHOOK=0 git push`（`git commit` も同じ）
- 作業を終える前のチェックは、同じ会話で3回続けて落ちたら自動で終了を許す

抜け道を使って push したときは、どの関門を外したか、なぜかを PR の説明に書く。

CI には抜け道を作らない。どうしても急ぐときは、リポジトリの管理者が判断してマージする。

抜け道を人だけのものにするのは、AI が自分で関門を外せると、テストを動かせないゴールにする意味がなくなるからだ。そのため、抜け道の置き場所（`.claude/phase`・`.claude/settings.local.json`・`~/.codex/config.toml` など）は、AI からは編集できないようにしている。

## テストの種類と置き場所

- テストは、種類ごとのフォルダの下をさらにモジュールごとに分ける（例: `tests/unit/inventory/`）。モジュールの分け方は `backend.md`
- 単体テスト（`tests/unit/`）: DB や外部 API を使わないテスト
  - 残量計算、減算の順番、在庫切れ予測などの純粋な関数は、ここで網羅する
  - DB や AI を使う処理は、ポートの偽物（`tests/fakes/`）に差し替えてテストする
- 統合テスト（`tests/integration/`）: 実際の DB（Supabase のローカル環境）に接続するテスト
  - ファイルの先頭に `pytestmark = pytest.mark.integration` を書く
  - DB を使うテストは `database_url` フィクスチャを使う。DB に接続できなければスキップされる
  - 出口のアダプタ（SQL を書く repository）はここでテストする
- 性質ベーステスト（Hypothesis）: たくさんの入力で「いつも成り立つこと」を確かめる
  - 例: 淹れた記録を減算してから取り消すと、元の残量に戻る
  - 例: 残量は 0 を下回らない
  - 単体テストと同じ場所に置く

統合テストを動かすときは、先に `pnpm exec supabase --workdir packages start` で DB を起動し、`apps/backend/.env` に `DATABASE_URL` を書く。CI では backend のジョブが Supabase を DB だけ起動して、統合テストも流す。CI ではスキップが1件でもあれば失敗にする（DB に接続できないと、統合テストは黙ってスキップされるため）。

## 自動で流れるチェック

| いつ | ruff | ty | lint-imports | pytest |
| --- | --- | --- | --- | --- |
| AI がファイルを編集した後 | ○（そのファイル） | ○（そのファイル） | × | × |
| AI が作業を終える前 | ○ | ○ | ○ | ○（test フェーズでは失敗を求める） |
| コミット前（lefthook pre-commit） | ○（直して取り込む） | × | × | × |
| push 前（lefthook pre-push） | × | ○ | ○ | ○ |
| CI（PR） | ○ | ○ | ○ | ○（Hypothesis の試行回数を増やす。Supabase を起動して統合テストも流し、スキップがあれば失敗にする） |

- Hypothesis の試行回数は、手元で 50 回、CI で 300 回
  - `HYPOTHESIS_PROFILE=ci` で切り替える（`tests/conftest.py`）
- テストが 0 件のときは、どこでも失敗扱いにする
- CI は PR でだけ動く
  - 動くのは、PR を出したとき・開き直したとき・push したとき・タイトルや説明やマージ先のブランチを変えたとき
  - main にマージしたあとには動かない
  - コンフリクトがある PR では、push しても動かない
- CI の backend のジョブは、アプリの API の型が最新かも確かめる
  - `apps/backend/scripts/export_openapi.py` と `apps/mobile` の `pnpm gen:api` を流し直し、`apps/mobile/src/api/` の `openapi.json`・`schema.gen.ts` が変わったら失敗にする（API を変えたのに書き出し直し忘れたとき）
  - backend のジョブが動く PR（`apps/backend/**` か、この2つのファイルを変えた PR）だけで確かめる

## 型と lint の設定

設定は `apps/backend/pyproject.toml` にある。

- ty: Astral が「mypy・pyright の strict 相当」として案内しているルールを有効にする
  - `dynamic-function-decorator-return`、`missing-type-argument`、`unsound-return` をエラーにする
  - `possibly-unresolved-reference` を警告にする
  - 警告も CI を落とす（`error-on-warning = true`）
- ruff: 既定のルールに次を足す
  - `ANN`: 型注釈を必須にする。ただし `tests/` では求めない
  - `PT`: pytest の書き方をそろえる
  - `SIM`: 冗長な書き方を直す
  - `RUF`: ruff 独自のルール。ただし全角のかっこなどを「紛らわしい文字」とする `RUF001`〜`RUF003` は外す
- pytest: `--strict-markers` で、登録していないマーカーをエラーにする
- import-linter: `backend.md` の依存のルールを、`[tool.importlinter]` に契約として書く
  - `uv run lint-imports` で検査する
  - ルールを変えるときは、先に `backend.md` を直す

型注釈を必須にするのは、AI が書いたコードの食い違いを ty で機械的に見つけるため。注釈がない関数は ty が中身を推論しきれず、見逃しが増える。日本語のコメントや文言を書くので、全角記号を咎めるルールは外した。

## 後で入れるもの

- 余裕があれば
  - Schemathesis（OpenAPI から API のテストを自動で作る）
  - inline-snapshot（レスポンスの形をスナップショットで固定する）
  - mutmut（テストがバグを見逃さないかを、コードをわざと壊して確かめる）
