"""Transport package: pick RFCOMM (macOS) or BLE GATT (Windows/Linux)."""

import platform


def make_transport(kind: str, address: str | None, name_filter: str | None):
    kind = kind.lower()
    if kind == "auto":
        kind = "rfcomm" if platform.system() == "Darwin" else "ble"

    if kind == "rfcomm":
        if platform.system() != "Darwin":
            raise SystemExit(
                "RFCOMM is macOS-only. Use --transport ble on Windows/Linux."
            )
        from .classic_macos import ClassicRfcommTransport

        if not address:
            raise SystemExit("RFCOMM needs a device address (MAC).")
        return ClassicRfcommTransport(address)

    if kind == "ble":
        from .ble_gatt import BleGattTransport

        return BleGattTransport(address, name_filter)

    raise SystemExit(f"Unknown transport: {kind}")
