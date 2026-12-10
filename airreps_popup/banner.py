"""Terminal MOTD banner for airreps-popup."""

from __future__ import annotations

import os
import sys

UNICODE_LOGO = (
    " █████╗ ██╗██████╗ ██████╗ ███████╗██████╗ ███████╗",
    "██╔══██╗██║██╔══██╗██╔══██╗██╔════╝██╔══██╗██╔════╝",
    "███████║██║██████╔╝██████╔╝█████╗  ██████╔╝███████╗",
    "██╔══██║██║██╔══██╗██╔══██╗██╔══╝  ██╔═══╝ ╚════██║",
    "██║  ██║██║██║  ██║██║  ██║███████╗██║     ███████║",
    "╚═╝  ╚═╝╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚═╝     ╚══════╝",
)

ASCII_LOGO = (
    "   _   ___ ___ ___ ___ ___  ___ ",
    "  /_\\ |_ _| _ \\ _ \\ __| _ \\/ __|",
    " / _ \\ | ||   /   / _||  _/\\__ \\",
    "/_/ \\_\\___|_|_\\_|_\\___|_|  |___/",
)

_RESET = "\033[0m"
_BOLD = "\033[1m"
_DIM = "\033[2m"
_CYAN = "\033[36m"
_BRIGHT_CYAN = "\033[96m"
_WHITE = "\033[97m"


def _supports_color(stream) -> bool:
    """Return True if ANSI color escapes should be emitted to `stream`."""
    if os.environ.get("NO_COLOR") is not None:
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    if not hasattr(stream, "isatty") or not stream.isatty():
        return False
    if os.environ.get("TERM") == "dumb":
        return False
    if sys.platform == "win32":
        return bool(
            os.environ.get("WT_SESSION")
            or os.environ.get("ANSICON")
            or os.environ.get("TERM_PROGRAM")
            or os.environ.get("TERM")
        )
    return True


def _supports_unicode(stream) -> bool:
    """Return True if `stream` can encode the Unicode block logo."""
    encoding = getattr(stream, "encoding", None) or "utf-8"
    try:
        UNICODE_LOGO[0].encode(encoding)
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def render_banner(*, version: str = "1.0.0", color: bool = False, unicode_ok: bool = True) -> str:
    """Build the CLI startup banner string."""
    logo = UNICODE_LOGO if unicode_ok else ASCII_LOGO
    sep = " · " if unicode_ok else " | "
    tagline = f"  POPUP & SERIAL TOOL{sep}Pro 3 V7 TB{sep}v{version}"
    rule_char = "─" if unicode_ok else "-"
    rule = "  " + rule_char * (len(logo[0]) - 2)

    if not color:
        return "\n".join(("", *logo, rule, tagline, ""))

    palette = (_WHITE, _WHITE, _BRIGHT_CYAN, _BRIGHT_CYAN, _CYAN, _CYAN)
    styled_logo = [
        f"{_BOLD}{palette[i % len(palette)]}{line}{_RESET}"
        for i, line in enumerate(logo)
    ]
    styled_rule = f"{_DIM}{_CYAN}{rule}{_RESET}"
    styled_tagline = f"{_DIM}{tagline}{_RESET}"
    return "\n".join(("", *styled_logo, styled_rule, styled_tagline, ""))


def print_banner(*, version: str = "1.0.0", stream=None) -> None:
    """Write the MOTD banner to `stream` (defaulting to sys.stdout)."""
    out = sys.stdout if stream is None else stream
    if sys.platform == "win32" and hasattr(out, "reconfigure"):
        try:
            out.reconfigure(encoding="utf-8")
        except Exception:
            pass
    text = render_banner(
        version=version,
        color=_supports_color(out),
        unicode_ok=_supports_unicode(out),
    )
    print(text, file=out)
