#!/bin/sh
# 在庫切れのプッシュ通知の内部 API を呼ぶ（systemd の team-c-stock-alerts.timer から毎日1回）
# INTERNAL_JOB_TOKEN は systemd が deploy/.env から渡す
# トークンがプロセスの一覧に出ないように、ヘッダーはコマンドの引数ではなく標準入力から curl に渡す
set -eu

: "${INTERNAL_JOB_TOKEN:?INTERNAL_JOB_TOKEN が設定されていない}"

printf 'Authorization: Bearer %s\n' "$INTERNAL_JOB_TOKEN" |
  curl --fail-with-body --silent --show-error --max-time 300 \
    --request POST --header @- \
    http://127.0.0.1:8000/internal/jobs/stock-alerts
