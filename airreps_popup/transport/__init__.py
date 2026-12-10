"""Transport package: Bluetooth Classic RFCOMM on macOS/Windows, BLE fallback."""

import platform


def default_transport() -> str:
    # Classic RFCOMM works on macOS and Windows. Linux/BLE-only hosts use ble.
    if platform.system() in ("Darwin", "Windows"):
        return "rfcomm"
    return "ble"


def make_transport(kind: str, address: str | None, name_filter: str | None):
    kind = kind.lower()
    if kind == "auto":
        kind = default_transport()

    if kind == "rfcomm":
        system = platform.system()
        if system == "Darwin":
            from .classic_macos import ClassicRfcommTransport
        elif system == "Windows":
            from .rfcomm_socket import ClassicRfcommTransport
        else:
            from .rfcomm_socket import ClassicRfcommTransport
        if not address:
            raise SystemExit("RFCOMM needs a device address.")
        return ClassicRfcommTransport(address)

    if kind == "ble":
        from .ble_gatt import BleGattTransport

        return BleGattTransport(address, name_filter)

    raise SystemExit(f"Unknown transport: {kind}")
