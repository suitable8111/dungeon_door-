#!/bin/zsh
set -e
cd "$(dirname "$0")"
export DD_PREVIEW_OFFLINE=1
export DD_PREVIEW_TITLE="Dungeon Door — Holiday Sprint Candidate (Offline)"
export DD_PREVIEW_DATA_DIR="$PWD/preview-data"
mkdir -p "$DD_PREVIEW_DATA_DIR"
if [ ! -e "$DD_PREVIEW_DATA_DIR/settings.json" ]; then
  printf '%s\n' '{"language":"ko"}' > "$DD_PREVIEW_DATA_DIR/settings.json"
fi
if [ -x /Library/Frameworks/Python.framework/Versions/3.11/bin/python3 ]; then
  exec /Library/Frameworks/Python.framework/Versions/3.11/bin/python3 main.py
fi
exec python3 main.py
