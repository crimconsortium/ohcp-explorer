#!/usr/bin/env bash
# Opens Explorer on Linux or macOS. The first time, it sets everything up (needs the internet once).
set -e
cd "$(dirname "$0")"
fail() { echo; echo "Something went wrong: $1"; read -r -p "Press Enter to close." _; exit 1; }
if [ ! -x .venv/bin/explorer ]; then
  echo "First-time setup. This needs an internet connection and takes a few minutes."
  PY=""
  for c in python3 python; do
    if command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then PY="$c"; break; fi
  done
  [ -n "$PY" ] || fail "Python 3.11 or later is needed. On Ubuntu: sudo apt install python3 python3-venv"
  "$PY" -m venv .venv || fail "could not make the .venv folder. On Ubuntu: sudo apt install python3-venv"
fi
if ! .venv/bin/python -c "import explorer, fastapi, uvicorn" 2>/dev/null; then
  .venv/bin/python -m pip install -q -e . || fail "could not install. See the message above."
fi
if [ ! -f data/ohcp/ohcp.sqlite3 ]; then
  echo "Downloading the transcripts and building the database."
  .venv/bin/explorer fetch || fail "could not download the transcripts."
  .venv/bin/explorer build || fail "could not build the database."
fi
exec .venv/bin/explorer app "$@"
