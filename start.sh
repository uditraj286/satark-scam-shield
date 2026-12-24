#!/bin/bash
# Start Satark Scam Shield and open it in the browser. Works without internet.
#   ./start.sh                 normal
#   SATARK_LLM=1 ./start.sh    also turn on the small LLM (slower, often wrong: see RESULTS.md)
cd "$(dirname "$0")" || exit 1
PY=.venv/bin/python

show() { echo "Satark is ready: $1"; [ -n "$SATARK_NO_BROWSER" ] || open "$1"; }
is_satark() { curl -s -m 2 "$1" 2>/dev/null | grep -q "<title>Satark Scam Shield</title>"; }

if [ ! -x "$PY" ]; then
  UV=$(command -v uv || echo "$HOME/.local/bin/uv")
  [ -x "$UV" ] || { echo "First-time setup is needed. See README.md."; exit 1; }
  echo "First-time setup (needs internet once)..."
  "$UV" sync || exit 1
fi
"$PY" -c "from satark import release as r; raise SystemExit(not r.usable())" 2>/dev/null || { echo "The model files are missing or damaged. See 'Train again' in README.md."; exit 1; }

for PORT in 8000 8001 8002 8003 8004 8005; do
  URL="http://127.0.0.1:$PORT/"
  if is_satark "$URL"; then echo "Already running."; show "$URL"; exit 0; fi
  lsof -nP -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1 || break
  echo "Port $PORT is used by another app, trying the next one."
  PORT=""
done
[ -n "$PORT" ] || { echo "Ports 8000 to 8005 are all busy. Close another app and try again."; exit 1; }

"$PY" -m uvicorn satark.api:app --host 127.0.0.1 --port "$PORT" --no-access-log --log-level warning &
SERVER=$!
trap 'kill $SERVER 2>/dev/null' EXIT
trap 'exit 0' INT TERM
for _ in $(seq 90); do
  if is_satark "$URL"; then show "$URL"; echo "Keep this window open. Press Control+C to stop."; wait $SERVER; exit; fi
  kill -0 $SERVER 2>/dev/null || { echo "The app could not start. The error is above."; exit 1; }
  sleep 0.5
done
echo "The app took too long to start."; exit 1
