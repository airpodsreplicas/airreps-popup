#!/usr/bin/env bash
# One-shot installer + launcher for airreps-popup (macOS/Linux).
# Safe to re-run: it reuses the venv and pulls the latest code.
# On macOS it installs a suitable Python automatically if none is found.
set -euo pipefail

DEST="${AIRREPS_POPUP_DIR:-$HOME/.airreps-popup}"
REPO="https://github.com/airpodsreplicas/airreps-popup.git"
ZIP="https://github.com/airpodsreplicas/airreps-popup/archive/refs/heads/main.zip"

# Print the path to a python3.10+ interpreter, or nothing.
find_python() {
  local cand
  for cand in python3 python3.13 python3.12 python3.11 python3.10 \
              /opt/homebrew/bin/python3 /usr/local/bin/python3; do
    if command -v "$cand" >/dev/null 2>&1; then
      if "$cand" -c 'import sys;raise SystemExit(0 if sys.version_info>=(3,10) else 1)' 2>/dev/null; then
        command -v "$cand"
        return 0
      fi
    fi
  done
  return 1
}

install_python_macos() {
  if command -v brew >/dev/null 2>&1; then
    echo "Python 3.10+ not found — installing it with Homebrew (this takes a minute)…"
    brew install python@3.12 >/dev/null 2>&1 || brew install python@3.13 >/dev/null 2>&1 || true
    hash -r 2>/dev/null || true
    return
  fi
  echo "Python 3.10+ not found — downloading the official installer…"
  local pkg="/tmp/airreps-python.pkg"
  curl -fsSL -o "$pkg" "https://www.python.org/ftp/python/3.12.7/python-3.12.7-macos11.pkg"
  echo "Installing Python (needs your password)…"
  sudo installer -pkg "$pkg" -target / >/dev/null
  rm -f "$pkg"
}

PY="$(find_python || true)"
if [ -z "$PY" ]; then
  if [ "$(uname -s)" = "Darwin" ]; then
    install_python_macos
    PY="$(find_python || true)"
    # A fresh python.org install lands here; add it for this run.
    if [ -z "$PY" ]; then
      for cand in /Library/Frameworks/Python.framework/Versions/3.1*/bin/python3*; do
        [ -x "$cand" ] && PY="$cand" && break
      done
    fi
  fi
fi
if [ -z "$PY" ]; then
  echo "Python 3.10+ could not be found or installed." >&2
  echo "Install it from https://www.python.org/downloads/ and re-run." >&2
  exit 1
fi
echo "Using Python: $PY"

if [ -d "$DEST/.git" ]; then
  git -C "$DEST" pull -q --ff-only || true
else
  rm -rf "$DEST"
  if command -v git >/dev/null 2>&1; then
    git clone -q "$REPO" "$DEST"
  else
    tmp="$(mktemp -d)"
    curl -fsSL -o "$tmp/src.zip" "$ZIP"
    unzip -q "$tmp/src.zip" -d "$tmp"
    mv "$tmp/airreps-popup-main" "$DEST"
    rm -rf "$tmp"
  fi
fi

[ -d "$DEST/.venv" ] || "$PY" -m venv "$DEST/.venv"
"$DEST/.venv/bin/pip" install -q -e "$DEST"

exec "$DEST/.venv/bin/python" -m airreps_popup "$@"
