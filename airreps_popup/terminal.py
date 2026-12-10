"""Read input from the real terminal even when stdin is a pipe (`curl | bash`)."""

import os
import sys

_tty = None


def _handle():
    global _tty
    if sys.stdin is not None and sys.stdin.isatty():
        return sys.stdin
    if _tty is None:
        try:
            _tty = open("/dev/tty")  # noqa: SIM115 - kept open for the session
        except OSError:
            return None
    return _tty


def read_line(prompt: str) -> str | None:
    """Print `prompt` and return the typed line, or None on EOF/no terminal."""
    handle = _handle()
    if handle is None:
        return None
    try:
        sys.stdout.write(prompt)
        sys.stdout.flush()
        line = handle.readline()
    except (OSError, KeyboardInterrupt):
        return None
    if line == "":
        return None
    return line.strip()


def close():
    global _tty
    if _tty is not None:
        try:
            _tty.close()
        except OSError:
            pass
        _tty = None


# Keep os imported for callers that check platforms alongside this module.
_ = os
