#!/usr/bin/env bash
# One-shot installer + launcher for airreps-popup (macOS/Linux).
# Safe to re-run: it reuses the venv and pulls the latest code.
set -euo pipefail

DEST="${AIRREPS_POPUP_DIR:-$HOME/.airreps-popup}"
REPO="https://github.com/airpodsreplicas/airreps-popup.git"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is required. Install it from https://www.python.org/downloads/ and re-run." >&2
  exit 1
fi

if [ ! -d "$DEST/.git" ]; then
  rm -rf "$DEST"
  git clone -q "$REPO" "$DEST"
else
  git -C "$DEST" pull -q --ff-only || true
fi

[ -d "$DEST/.venv" ] || python3 -m venv "$DEST/.venv"
"$DEST/.venv/bin/pip" install -q -e "$DEST"

# With `curl ... | bash`, stdin is the pipe, so menus can't read keys. Run the
# tool with the real terminal attached when one exists.
if [ -t 0 ]; then
  exec "$DEST/.venv/bin/python" -m airreps_popup "$@"
elif [ -e /dev/tty ]; then
  exec "$DEST/.venv/bin/python" -m airreps_popup "$@" </dev/tty
else
  exec "$DEST/.venv/bin/python" -m airreps_popup "$@"
fi
