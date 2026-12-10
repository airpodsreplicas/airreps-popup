"""Find paired Bluetooth earbuds on Windows so the user just picks a name.

Windows exposes paired devices (and their Bluetooth addresses) through WMI /
Plug-and-Play. The address is the last hex block of a BTHENUM instance id, so we
enumerate those, keep earbud-like names, and let the user choose — no typing a
MAC by hand.
"""

import csv
import io
import re
import subprocess

from .terminal import read_line

_ADDR = re.compile(r"&0&([0-9A-Fa-f]{12})_")
_LIKE = ("airpod", "earbud", "buds", " pro", "tb", "tws", "pod")


def _run_powershell(script: str) -> str:
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True,
            text=True,
            timeout=25,
            check=False,
        )
        return out.stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def list_paired_earbuds():
    """Return [(address, name)] for paired Bluetooth earbuds, formatted aa:bb:.."""
    script = (
        "Get-PnpDevice -Class Bluetooth -ErrorAction SilentlyContinue | "
        "Where-Object { $_.InstanceId -match 'BTHENUM' } | "
        "Select-Object FriendlyName, InstanceId | ConvertTo-Csv -NoTypeInformation"
    )
    text = _run_powershell(script)
    found = []
    seen = set()
    for row in csv.DictReader(io.StringIO(text)):
        instance = row.get("InstanceId") or ""
        name = (row.get("FriendlyName") or "").strip()
        match = _ADDR.search(instance)
        if not match:
            continue
        raw = match.group(1).upper()
        if len(raw) != 12 or raw in seen:
            continue
        seen.add(raw)
        address = ":".join(raw[i:i + 2] for i in range(0, 12, 2))
        found.append((address, name or "(unknown device)"))
    return found


def choose_address() -> str:
    devices = list_paired_earbuds()
    earbuds = [d for d in devices if any(w in d[1].lower() for w in _LIKE)]
    pool = earbuds or devices
    if not pool:
        raise SystemExit(
            "No paired Bluetooth earbuds found. Pair them to Windows first "
            "(Settings > Bluetooth & devices), then re-run."
        )
    if len(pool) == 1:
        print(f"Using {pool[0][1]} ({pool[0][0]}).")
        return pool[0][0]

    print("Paired earbuds:")
    for index, (address, name) in enumerate(pool, start=1):
        print(f"  [{index}] {name}  ({address})")

    fallback = pool[0][0]
    while True:
        raw = read_line("Pick a device number: ")
        if raw is None or not raw:
            print(f"Using {pool[0][1]} ({fallback}).")
            return fallback
        try:
            choice = int(raw)
            if 1 <= choice <= len(pool):
                return pool[choice - 1][0]
        except ValueError:
            pass
        print("Enter a number from the list.")
