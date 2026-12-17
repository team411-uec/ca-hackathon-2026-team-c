#!/bin/sh
# 在庫切れのプッシュ通知の内部 API を呼ぶ（systemd の team-c-stock-alerts.timer から毎日1回）
# INTERNAL_JOB_TOKEN は systemd が deploy/.env から渡す
# トークンがプロセスの一覧に出ないように、ヘッダーはコマンドの引数ではなく標準入力から curl に渡す
set -eu

: "${INTERNAL_JOB_TOKEN:?INTERNAL_JOB_TOKEN が設定されていない}"

# VM の起動直後やデプロイの途中は api がまだ受け付けないので、/health が返るまで待つ（10秒おきに30回まで）
# POST はやり直さない（送ったかどうか分からないまま、二重に送らないため）
tries=0
until curl --silent --fail --output /dev/null --max-time 5 http://127.0.0.1:8000/health; do
  tries=$((tries + 1))
  if [ "$tries" -ge 30 ]; then
    echo "api が起動しない（/health を30回確かめた）" >&2
    exit 1
  fi
  sleep 10
done

printf 'Authorization: Bearer %s\n' "$INTERNAL_JOB_TOKEN" |
  curl --fail-with-body --silent --show-error --max-time 300 \
    --request POST --header @- \
    http://127.0.0.1:8000/internal/jobs/stock-alerts
