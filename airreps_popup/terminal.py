"""Read input from the real terminal even when stdin is a pipe (`curl | bash`)."""

import sys

_tty = None


def _console():
    """Open the controlling terminal cross-platform, or return None."""
    global _tty
    if _tty is not None:
        return _tty
    # Unix: /dev/tty. Windows: CONIN$ is the console input even with piped stdin.
    for path in ("CONIN$", "/dev/tty"):
        try:
            _tty = open(path)  # noqa: SIM115 - kept open for the session
            return _tty
        except OSError:
            continue
    return None


def _handle():
    if sys.stdin is not None and sys.stdin.isatty():
        return sys.stdin
    return _console()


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
