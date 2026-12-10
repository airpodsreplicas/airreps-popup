"""airreps-popup - turn the AirPods iOS popup on or off (AirPods Pro 3 V7 TB).

The popup is a firmware flag on the earbuds, so it persists and applies to every
phone, including iPhone. Works over the Airoha RACE protocol; no FlyCC, no
Android required. Scoped to YFY firmware (the Pro 3 V7 TB); other chipsets are
rejected before anything is written.
"""

import argparse
import asyncio
import sys

from . import protocol
from .banner import print_banner
from .terminal import read_line
from .transport import make_transport

__version__ = "1.0.0"


def _print_state(state):
    if state is True:
        print("Popup is currently: ON")
    elif state is False:
        print("Popup is currently: OFF (suppressed)")
    else:
        print("Popup state: could not read from the earbuds.")


def _config_path():
    import pathlib

    return pathlib.Path.home() / ".airreps-popup" / "config"


def _saved_address():
    try:
        return _config_path().read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def _save_address(address: str):
    try:
        _config_path().parent.mkdir(parents=True, exist_ok=True)
        _config_path().write_text(address, encoding="utf-8")
    except OSError:
        pass


def _ask_address():
    saved = _saved_address()
    hint = (
        "Enter the earbuds' Bluetooth address (e.g. 07:11:31:10:81:90).\n"
        "On Windows find it under Settings > Bluetooth & devices, or run "
        "\"Get-PnpDevice -Class Bluetooth\" in PowerShell.\n"
    )
    if saved:
        hint = f"Bluetooth address [Enter for {saved}]: "
    print(hint)
    from .terminal import read_line

    while True:
        raw = read_line("Address: " if not saved else "")
        if raw is None:
            if saved:
                return saved
            raise SystemExit("No address given.")
        raw = raw.strip().replace("-", ":").upper()
        if not raw and saved:
            return saved
        parts = raw.split(":")
        if len(parts) == 6 and all(len(p) == 2 for p in parts):
            _save_address(raw)
            return raw
        print("That doesn't look like an address (need six pairs like 07:11:31:10:81:90).")


async def _run(args):
    import platform

    transport_kind = args.transport
    if transport_kind == "auto":
        transport_kind = "rfcomm" if platform.system() in ("Darwin", "Windows") else "ble"

    address = args.address
    if not address and transport_kind == "rfcomm":
        if platform.system() == "Darwin":
            from .devices import choose_address

            address = choose_address()
        elif platform.system() == "Windows":
            from .devices_windows import choose_address as choose_win

            try:
                address = choose_win()
            except SystemExit:
                address = _ask_address()  # manual fallback if enumeration fails

    transport = make_transport(transport_kind, address, args.name)
    try:
        await transport.open()
        # Handshake so the buds start answering on the vendor channel.
        await transport.exchange(protocol.check_device_frame(), wait=1.0)

        # Gate on a real YFY settings array before touching anything (popup OR
        # serial). Units that aren't YFY (e.g. plain Airoha 1562AE) either don't
        # answer 0x2100 or return something that won't parse, so we don't
        # overwrite the wrong setting or NVKEY.
        state = protocol.parse_popup_state(
            await transport.exchange(protocol.read_settings_frame())
        )
        if state is None:
            print(
                "This unit doesn't expose the YFY settings channel (0x2100/0x0A).\n"
                "It's only supported on YFY firmware such as the AirPods Pro 3 V7 TB.\n"
                "Nothing was changed.",
                file=sys.stderr,
            )
            return 2

        if args.command == "serial":
            return await _serial(transport, args)

        if args.command == "status":
            _print_state(state)
            return 0

        suppress = args.command == "off"

        await transport.exchange(
            protocol.set_popup_frame(suppress), wait=1.2
        )
        # Confirm by reading the flag back.
        state = protocol.parse_popup_state(
            await transport.exchange(protocol.read_settings_frame())
        )
        want = not suppress  # popup ON when suppress is False
        if state == want:
            print("Done. Popup is now:", "OFF (suppressed)" if suppress else "ON")
            return 0
        _print_state(state)
        print("Warning: could not confirm the new value. Re-run 'status' to check.")
        return 1
    finally:
        await transport.close()


async def _serial(transport, args):
    """Read or set the serial number (NVKEY 0xFB01) on both earbuds."""
    value = args.value
    if value is None:
        current = protocol.parse_nvkey(
            await transport.exchange(protocol.read_nvkey_frame(protocol.SERIAL_NVKEY))
        )
        if not current:
            print("Could not read the serial from this unit.", file=sys.stderr)
            return 2
        print("Serial:", current.decode("latin1"))
        return 0

    value = value.strip()
    if not value.isascii() or len(value) > protocol.SERIAL_MAX:
        print(
            f"Serial must be ASCII and at most {protocol.SERIAL_MAX} characters.",
            file=sys.stderr,
        )
        return 2
    raw = value.encode("latin1")

    peer = protocol.parse_peer(
        await transport.exchange(protocol.destinations_frame(), wait=1.0)
    )
    write_frame = protocol.write_nvkey_frame(protocol.SERIAL_NVKEY, raw)

    ok = protocol.parse_write_ok(await transport.exchange(write_frame, wait=1.2))
    if not ok:
        print("The earbuds rejected the serial write.", file=sys.stderr)
        return 1
    if peer:
        await transport.exchange(
            protocol.relay_frame(write_frame, peer[0], peer[1]), wait=1.2
        )

    check = protocol.parse_nvkey(
        await transport.exchange(protocol.read_nvkey_frame(protocol.SERIAL_NVKEY))
    )
    if check == raw:
        where = "both earbuds" if peer else "the earbuds"
        print(f"Done. Serial is now {value} on {where}.")
        print("Reconnect (or re-pair) for it to show in the Bluetooth/About info.")
        return 0
    print("Write was sent but read-back didn't match. Re-run without a value to check.")
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="airreps-popup",
        description="Toggle the iOS popup and set the serial number on the AirPods "
        "Pro 3 V7 TB (YFY firmware). Other chipsets are rejected, not overwritten.",
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=["on", "off", "status", "serial"],
        help="on/off = popup, status = read popup, serial = show or set the serial "
        "(serial <value> to change it); omit for an interactive menu",
    )
    parser.add_argument(
        "value",
        nargs="?",
        help="new serial when the command is 'serial' (e.g. serial QXNRHHYXP6)",
    )
    parser.add_argument(
        "--transport",
        choices=["auto", "rfcomm", "ble"],
        default="auto",
        help="auto (RFCOMM on macOS, BLE elsewhere), rfcomm (macOS), ble (BLE GATT)",
    )
    parser.add_argument(
        "--address",
        help="Bluetooth address of the earbuds (required for rfcomm; "
        "optional for ble to skip discovery)",
    )
    parser.add_argument(
        "--name",
        help="BLE discovery name filter (e.g. your earbud name) for ble",
    )
    parser.add_argument(
        "--no-banner",
        action="store_true",
        help="skip printing the startup banner",
    )
    args = parser.parse_args(argv)

    if not args.no_banner:
        print_banner(version=__version__)

    if not args.command:
        command, value = _menu()
        args.command = command
        if value is not None:
            args.value = value

    try:
        return asyncio.run(_run(args))
    except RuntimeError as exc:
        print("Error:", exc, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


def _menu():
    print("What do you want to do?")
    print("  1) Turn the popup OFF")
    print("  2) Turn the popup ON")
    print("  3) Just show the current state")
    print("  4) Set the serial number")
    while True:
        choice = read_line("Pick 1-4: ")
        if choice is None or not choice:
            return ("status", None)
        if choice in ("1", "2", "3"):
            return ({"1": "off", "2": "on", "3": "status"}[choice], None)
        if choice == "4":
            val = read_line("New serial (reconnect after): ")
            return ("serial", val.strip() if val else None)
        print("Enter 1, 2, 3 or 4.")



if __name__ == "__main__":
    sys.exit(main())
