#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$APP_DIR/tmp"
PID_FILE="$TMP_DIR/server.pid"
LOG_FILE="$TMP_DIR/server.log"

mkdir -p "$TMP_DIR"
cd "$APP_DIR"

if [[ -f "$PID_FILE" ]]; then
  OLD_PID="$(cat "$PID_FILE" || true)"
  if [[ -n "${OLD_PID:-}" ]] && kill -0 "$OLD_PID" 2>/dev/null; then
    kill "$OLD_PID" 2>/dev/null || true
    for _ in $(seq 1 20); do
      if ! kill -0 "$OLD_PID" 2>/dev/null; then
        break
      fi
      sleep 0.2
    done
    kill -9 "$OLD_PID" 2>/dev/null || true
  fi
  rm -f "$PID_FILE"
fi

PORT="$(grep -E '^PORT=' .env 2>/dev/null | cut -d= -f2 | tr -d '[:space:]' || true)"
PORT="${PORT:-8765}"

nohup python3 -m src.main </dev/null >"$LOG_FILE" 2>&1 &
NEW_PID=$!
echo "$NEW_PID" > "$PID_FILE"

for _ in $(seq 1 25); do
  if curl -fsS "http://127.0.0.1:${PORT}/api/health" >/dev/null 2>&1; then
    echo "OK: «Траты» запущен (PID $NEW_PID, порт $PORT)"
    curl -sS "http://127.0.0.1:${PORT}/api/health"
    echo ""
    exit 0
  fi
  sleep 0.25
done

echo "ERROR: сервер не ответил на порту $PORT. Хвост лога:" >&2
tail -n 30 "$LOG_FILE" >&2 || true
exit 1
