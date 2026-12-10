"""Find paired AirPods-style devices on macOS so the user can just pick one."""

import platform

import IOBluetooth

from .terminal import read_line


def _is_earbud_like(device) -> bool:
    name = (device.name() or "").lower()
    market = ("airpod", "earbud", "buds", "pro", "tb", "tws", "pod")
    return any(word in name for word in market)


def list_paired_earbuds():
    """Return [(address, name, connected)] for likely AirPods, connected first."""
    devices = IOBluetooth.IOBluetoothDevice.pairedDevices() or []
    found = []
    for device in devices:
        if _is_earbud_like(device):
            found.append(
                (device.getAddressString(), device.name() or "(no name)", bool(device.isConnected()))
            )
    found.sort(key=lambda item: not item[2])
    return found


def choose_address() -> str:
    if platform.system() != "Darwin":
        raise SystemExit("Address auto-detect is macOS-only; pass --address on this OS.")
    devices = list_paired_earbuds()
    if not devices:
        raise SystemExit(
            "No paired AirPods-like devices found. Pair the earbuds to this Mac first, "
            "or pass --address."
        )
    if len(devices) == 1:
        address, name, _connected = devices[0]
        print(f"Using {name} ({address}).")
        return address

    print("Paired earbuds:")
    for index, (address, name, connected) in enumerate(devices, start=1):
        flag = "connected" if connected else "not connected"
        print(f"  [{index}] {name}  ({address}, {flag})")

    # Connected devices are sorted first, so the fallback is the best guess.
    fallback = devices[0][0]
    while True:
        raw = read_line("Pick a device number: ")
        if raw is None:
            print(f"No input; using {devices[0][1]} ({fallback}).")
            return fallback
        if not raw:
            print(f"Using {devices[0][1]} ({fallback}).")
            return fallback
        try:
            choice = int(raw)
            if 1 <= choice <= len(devices):
                return devices[choice - 1][0]
        except ValueError:
            pass
        print("Enter a number from the list.")
