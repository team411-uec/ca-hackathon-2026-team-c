# 品質管理

対象: バックエンド（`apps/backend`）を書く人と、AI（Claude Code など）にバックエンドを書かせる人

## TL;DR

- バックエンドは「人が受け入れ条件を書く → AI がテストを書く → 人がテストをレビューする → AI が実装する」の順で進める
- テストを書く段階と実装する段階を `.claude/phase` で切り替え、Claude Code が触れるファイルをフックで制限する
- Claude Code がバックエンドを変えたら、ruff・ty・pytest が通るまで作業を終わらせない
- 型は ty、lint と整形は ruff で、警告でも CI を落とす
- テストは単体（DB なし）、統合（実際の DB）、性質ベース（Hypothesis）の3種類

## 進め方

1. 人が受け入れ条件を書く
   - 仕様に関わるものは `docs/` に書く
   - 小さな変更なら Issue や PR の説明でよい
2. `echo test > .claude/phase` にして、AI にテストを書かせる
   - 例を使うテストと、Hypothesis の性質ベーステストの両方を書かせる
   - テストが失敗する（Red）ことを確かめる
3. 人がテストをレビューして、マージ（またはコミット）する
4. `echo implement > .claude/phase` にして、AI に実装させる
   - テストと `docs/` は編集できない
   - 全チェックが通るまで作業は終わらない
5. PR を出し、CI が通ったらレビューしてマージする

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

## Claude Code のフック

設定は `.claude/settings.json`、スクリプトは `.claude/hooks/` にある。チームで共有するので、コミットする。

- 編集の前（PreToolUse、`guard_phase.py`）: フェーズに合わないファイルの編集を止める
  - `.claude/hooks/`・`.claude/settings.json`・`.claude/phase` は、フェーズに関係なく編集を止める
  - Bash から上の3つを書き換えるコマンド（`>`、`rm`、`mv`、`sed -i` など）も止める。`cat` など読むだけなら止めない
- 編集の後（PostToolUse、`check_python_file.py`）: 編集した `apps/backend` の `.py` に ruff check・ruff format --check・ty check をかける
  - 問題があれば、その結果を Claude に返して直させる
- 作業を終える前（Stop、`backend_gate.py`）: `apps/backend` に変更があれば、ruff・ty・pytest を全部流す
  - 落ちたら作業を終わらせず、結果を Claude に返す
  - 同じ会話で3回続けて落ちたら、終了を許す。直せない状態で無限に続けさせないため。その場合も CI で止まる

ただし、フックは「うっかり」を防ぐもので、抜け道はある。Bash でスクリプトを書いて実行すれば、保護したファイルも書き換えられる。なので、最後の砦は CI と人のレビューで、PR の差分に `apps/backend/tests/` や `.claude/` が入っていたら理由を確かめる。

フックは `uv` で Python を動かすので、`uv` が入っていれば macOS・Linux で動く。Windows ネイティブでは試していない。

## テストの種類と置き場所

- 単体テスト（`tests/unit/`）: DB や外部 API を使わないテスト
  - 残量計算、減算の順番、在庫切れ予測などの純粋な関数は、ここで網羅する
  - DB や AI を使う処理は、偽物（fake）に差し替えてテストする
- 統合テスト（`tests/integration/`）: 実際の DB（Supabase のローカル環境）に接続するテスト
  - ファイルの先頭に `pytestmark = pytest.mark.integration` を書く
  - DB を使うテストは `database_url` フィクスチャを使う。DB に接続できなければスキップされる
  - リポジトリ（SQL を書く層）はここでテストする
- 性質ベーステスト（Hypothesis）: たくさんの入力で「いつも成り立つこと」を確かめる
  - 例: 淹れた記録を減算してから取り消すと、元の残量に戻る
  - 例: 残量は 0 を下回らない
  - 単体テストと同じ場所に置く

統合テストを動かすときは、先に `pnpm exec supabase --workdir packages start` で DB を起動し、`apps/backend/.env` に `DATABASE_URL` を書く。CI ではまだ DB を立てていないので、統合テストはスキップされる。

## 自動で流れるチェック

| いつ | ruff | ty | pytest |
| --- | --- | --- | --- |
| Claude Code がファイルを編集した後 | ○（そのファイル） | ○（そのファイル） | × |
| Claude Code が作業を終える前 | ○ | ○ | ○ |
| コミット前（lefthook pre-commit） | ○（直して取り込む） | × | × |
| push 前（lefthook pre-push） | × | ○ | ○ |
| CI（PR・main） | ○ | ○ | ○（Hypothesis の試行回数を増やす） |

- Hypothesis の試行回数は、手元で 50 回、CI で 300 回
  - `HYPOTHESIS_PROFILE=ci` で切り替える（`tests/conftest.py`）
- テストが 0 件のとき、pytest は失敗扱いになる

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

型注釈を必須にするのは、AI が書いたコードの食い違いを ty で機械的に見つけるため。注釈がない関数は ty が中身を推論しきれず、見逃しが増える。日本語のコメントや文言を書くので、全角記号を咎めるルールは外した。

## 後で入れるもの

- アーキテクチャが決まってから: import-linter（層の依存の向きを検査する）
- 余裕があれば
  - Schemathesis（OpenAPI から API のテストを自動で作る）
  - inline-snapshot（レスポンスの形をスナップショットで固定する）
  - mutmut（テストがバグを見逃さないかを、コードをわざと壊して確かめる）
- CI で Supabase を起動して、統合テストも流す
