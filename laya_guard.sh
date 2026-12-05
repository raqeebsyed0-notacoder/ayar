#!/usr/bin/env bash
# Keep the one local Laya decision service answering on 127.0.0.1:8020.
# Silent while healthy. One restart attempt, then one clear failure line.
set -uo pipefail

URL="http://127.0.0.1:8020/health"

ok() {
  local body
  body="$(curl -s -m 5 "$URL" 2>/dev/null || true)"
  case "$body" in
    *'"status":"ok"'*|*'"status": "ok"'*) return 0 ;;
    *) return 1 ;;
  esac
}

if ok; then
  exit 0
fi

systemctl --user restart laya-decide.service || true

for _ in 1 2 3 4 5 6 7 8 9 10; do
  sleep 3
  if ok; then
    echo "LAYA RECOVERED: restarted laya-decide.service and /health answers ok"
    exit 0
  fi
done

echo "LAYA DOWN: laya-decide.service did not answer ok on $URL after one restart"
exit 1
