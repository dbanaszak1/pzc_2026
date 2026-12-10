#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
APP=${APP:-app}
BASE=http://127.0.0.1:8080

WEB_CONCURRENCY=2 .venv/bin/gunicorn --config gunicorn.conf.py --bind 127.0.0.1:8080 "$APP:app" >/dev/null 2>&1 &
trap 'kill $!' EXIT
until curl -fs "$BASE/" >/dev/null; do sleep 0.2; done

POST=$(curl -sS -w ' HTTP %{http_code}' -H 'Content-Type: application/json' -d '{"reference":"zamowienie-17"}' "$BASE/receipts" | tr -d "\n")
echo "$POST"
ID=$(sed -E 's/.*"id":"([0-9a-f]+)".*/\1/' <<<"$POST")

declare -A seen=()
while (( ${#seen[@]} < 2 )); do
  r=$(curl -sS -w ' HTTP %{http_code}' "$BASE/receipts/$ID" | tr -d "\n")
  pid=$(sed -E 's/.*"pid":([0-9]+).*/\1/' <<<"$r")
  [[ -z ${seen[$pid]:-} ]] && { echo "$r"; seen[$pid]=1; }
done
