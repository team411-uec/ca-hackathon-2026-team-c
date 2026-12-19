# 設計ドキュメント

紅茶管理システム（チームC）の設計資料です。仕様の正本は `spec.md` で、ほかの資料はそこから起こした設計案です。食い違いがあれば `spec.md` を優先し、設計案のほうを直してください。

| ファイル | 内容 | 主に読む人 |
| --- | --- | --- |
| [spec.md](spec.md) | 仕様書（機能・決定事項・未決事項） | 全員 |
| [architecture.md](architecture.md) | システム構成、デプロイ、認証、AI呼び出しの方針 | 全員 |
| [backend.md](backend.md) | バックエンドの設計（ヘキサゴナル、モジュールの分け方、ポート、使うライブラリ） | バックエンド |
| [frontend.md](frontend.md) | アプリの設計（feature の分け方、ルート、状態の持ち方、API の呼び出し、偽の API） | フロント |
| [er.md](er.md) | ER図とテーブル定義 | バックエンド |
| [usecases.md](usecases.md) | ユースケース図と、ユースケースごとの画面・API・処理の流れの対応 | 全員 |
| [sequences.md](sequences.md) | 機能ごとの処理の流れ（写真登録・淹れる・おすすめ・編集・通知） | 全員 |
| [api.md](api.md) | FastAPI のエンドポイント一覧 | フロント・バック |
| [screens.md](screens.md) | 画面一覧と画面遷移 | フロント・デザイン |
| [deploy-oci.md](deploy-oci.md) | 本番の API を OCI の VM に置く手順（VM の作成、ファイアウォール、Docker、HTTPS、定期実行） | インフラ |
| [demo.md](demo.md) | デモ用のアプリを EAS Build で作って端末に入れる手順、事前に登録する茶葉、デモのシナリオ | 全員 |
| [quality.md](quality.md) | テストの書き方と進め方、品質チェック（Claude Code のフック・CI・型・lint） | バックエンド |

## 設計案で仕様書に足したもの

仕様書に書かれていないが、実装に必要なので設計案で追加したものです。チームで確認してください。

- `users.is_admin`：tips を承認する管理者を表す列
- `ai_usage` と `recommendation_cache`：AI Engine の無償枠対策（回数制限とキャッシュ）のためのテーブル
- 在庫切れのプッシュ通知を毎日送るための定期実行（VM の systemd timer から FastAPI を呼ぶ）
