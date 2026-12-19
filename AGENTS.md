# AGENTS.md

家の紅茶（茶葉）を写真とバーコードで登録・在庫管理し、AI でおすすめを出すモバイルアプリです（ハッカソン チームC）。

## 最初に読む

- 仕様の正本は `docs/spec.md`。機能・決定事項・未決事項はここにある
- 作業に関係する資料だけを下の「マップ」から開く。全部読む必要はない

## 守ること

- アプリから DB・Storage・AI・外部API を直接呼ばない。アプリが直接使ってよいのはログイン（Supabase Auth）だけで、それ以外は FastAPI 経由にする
- `teas`（共有の茶葉情報）はユーザー同士で編集する。書き込みは必ず FastAPI を通し、変更は `tea_edits` に履歴として残す。本人だけに反映する値は `user_tea_notes`（自分用メモ）に入れる
- AI が teas を埋めるのは、新しい茶葉を登録するときの空欄だけ。既存の値を AI で書き換えない
- AI の返却は JSON スキーマで検証し、失敗したら手入力にフォールバックする
- 残量計算・淹れた記録の減算と取り消し・在庫切れ予測は純粋な関数に切り出し、テストを先に書く（TDD）
- バックエンドはヘキサゴナル＋機能ごとのモジュールで書く（`docs/backend.md`）
  - `domain/` は標準ライブラリだけを import する（FastAPI・Pydantic・psycopg を使わない）
  - 他のモジュールは `api.py` だけを import する。テーブルへの書き込みは、そのテーブルを持つモジュールだけが行う
  - DB は psycopg の生 SQL で書く。ORM（SQLModel・SQLAlchemy）は入れない
- AI の呼び出し回数には上限がある（1人1日：今日のおすすめ1回、提案し直し1回、写真の読み取り8回。全ユーザー合計の月：チャット2,700回、埋め込み9,000回）。呼び出しを増やす変更は、上限と無償枠（チャット月3,000回）を確認してから
- `.env` や API キーはコミットしない
- 仕様と食い違う実装にするときは、先に `docs/` を直す
- バックエンドはテストを先に書き、人がレビューしてから実装する。実装中にテストを書き換えて通さない。テストが間違っていると思ったら、編集せずに理由を報告する（詳しくは `docs/quality.md`）
- `.claude/phase` が `implement` のときはテストと `docs/` を、`test` のときは `apps/backend/src/` を編集できない。`test` のときは、新しいテストが失敗する（Red）状態で作業を終える。`.claude/hooks/`・`.claude/settings.json`・`.claude/settings.local.json`・`.claude/phase`・`.codex/` と、ホームの Claude Code・Codex の設定はいつでも編集できない（Claude Code と Codex のフックで止める）
- ドキュメントとコメントは日本語で書く
- PR を出したら、`.claude/agents/pr-reviewer.md` の手順で検証し、結果を人に報告する。Claude Code ではサブエージェント `pr-reviewer` に PR 番号を渡して使う

## コマンド

ツールのバージョンは proto（`.prototools`）と mise（`mise.toml`）で固定している：Node 24、pnpm 12、uv 0.13。Python は 3.14。

| 用途 | 場所 | コマンド |
| --- | --- | --- |
| 依存の取得（JS） | ルート | `pnpm install` |
| アプリの起動 | `apps/mobile` | `pnpm start`（先に `.env.example` を `.env` にコピーする） |
| アプリの lint | `apps/mobile` | `pnpm lint` |
| アプリの型チェック | `apps/mobile` | `pnpm exec tsc --noEmit` |
| アプリのテスト | `apps/mobile` | `pnpm test` |
| 部品の確認（Storybook） | `apps/mobile` | 端末：`pnpm storybook`、ブラウザ：`pnpm storybook:web` |
| API の型の書き出し（バックエンド） | `apps/backend` | `uv run python scripts/export_openapi.py`（`apps/mobile/src/api/openapi.json` に書く。API を変えたら同じ PR で流す） |
| API の型の生成（アプリ） | `apps/mobile` | `pnpm gen:api`（`src/api/openapi.json` から `schema.gen.ts` を作る） |
| アプリにパッケージ追加 | `apps/mobile` | `pnpm exec expo install <package>` |
| 依存の取得（Python） | `apps/backend` | `uv sync --locked` |
| API の起動 | `apps/backend` | `uv run fastapi dev src/server/main.py` |
| Supabase の起動・確認・停止 | ルート | `pnpm exec supabase --workdir packages start` / `status` / `stop` |
| API の lint・整形 | `apps/backend` | `uv run ruff check .` / `uv run ruff format .` |
| API の型チェック | `apps/backend` | `uv run ty check` |
| API の依存のルールの検査 | `apps/backend` | `uv run lint-imports` |
| API のテスト | `apps/backend` | `uv run pytest`（統合テストだけ：`uv run pytest -m integration`。Supabase が起動していないとスキップ） |

## マップ

| やりたいこと | 見る場所 |
| --- | --- |
| 機能の仕様、決まったこと・決まっていないことを知る | `docs/spec.md` |
| 全体の構成、認証の流れ、AI 呼び出しの方針、環境変数を知る | `docs/architecture.md` |
| テーブル・列・リレーションを知る、マイグレーションを書く | `docs/er.md` → `packages/supabase/` |
| バックエンドのコードをどこに置くか、どのモジュールが何を持つかを知る | `docs/backend.md` |
| バックエンドのテストを書く・レビュー済みテストに沿って実装する | `.claude/skills/backend-implementation/SKILL.md` |
| エンドポイントを追加・変更する | `docs/api.md` → `docs/backend.md`（担当モジュール） → `apps/backend/src/server/` |
| ユーザーが何をできるか、ある機能の画面・API・処理の流れを一度に引く | `docs/usecases.md` |
| 処理の順番（写真登録・淹れる・おすすめ・編集・通知）を知る | `docs/sequences.md` |
| 画面を作る、画面とAPIの対応を知る | `docs/screens.md` → `apps/mobile/src/app/` |
| アプリのコードをどこに置くか、どの feature が何を持つかを知る | `docs/frontend.md` → `apps/mobile/src/` |
| Expo / React Native のコードを書く | `apps/mobile/AGENTS.md`（Expo は版ごとに API が変わるので、必ず版に合ったドキュメントを確認する） |
| バックエンドの環境構築・DB 接続 | `apps/backend/README.md`、`apps/backend/example.env` |
| 本番の API をデプロイ・更新する（OCI の VM） | `docs/deploy-oci.md` → `deploy/`、`apps/backend/Dockerfile` |
| デモ用のアプリをビルドする・デモを通す（EAS Build） | `docs/demo.md` → `apps/mobile/eas.json` |
| DB 接続の取り方 | `apps/backend/src/server/shared/db.py`（引数に `Db` 型を書く） |
| アダプタを組み立てる、ルーターを登録する | `apps/backend/src/server/main.py` |
| 設定値の読み込み | `apps/backend/src/server/config.py` |
| Supabase のローカル設定 | `packages/supabase/config.jsonc` |
| テストを書く、品質チェック（フック・CI・型・lint）の仕組みを知る | `docs/quality.md` → `apps/backend/tests/` |
| 設計書を書く・直す | `.claude/skills/design-doc-writing/SKILL.md` |
| PR を検証・評価する | `.claude/agents/pr-reviewer.md` |
| 資料の一覧と、設計案で足したもの | `docs/README.md` |

## ディレクトリ

```text
apps/
  mobile/     Expo アプリ（expo-router、画面は src/app/）
  backend/    FastAPI（src/server/。モジュールの構成は docs/backend.md）
deploy/       本番の VM で動かす構成（compose・Caddy・定期実行。手順は docs/deploy-oci.md）
packages/
  supabase/   Supabase のローカル設定・マイグレーション
docs/         仕様書と設計資料
```
