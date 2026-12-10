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
from .terminal import read_line
from .transport import make_transport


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

        # Gate on a real YFY settings array before touching anything. Units that
        # aren't YFY (e.g. plain Airoha 1562AE) either don't answer 0x2100 or
        # return something that won't parse, so we don't overwrite the wrong field.
        state = protocol.parse_popup_state(
            await transport.exchange(protocol.read_settings_frame())
        )
        if state is None:
            print(
                "This unit doesn't expose the YFY popup setting (0x2100/0x0A).\n"
                "It's only supported on YFY firmware such as the AirPods Pro 3 V7 TB.\n"
                "Nothing was changed.",
                file=sys.stderr,
            )
            return 2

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


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="airreps-popup",
        description="Turn the iOS popup on or off for the AirPods Pro 3 V7 TB "
        "(YFY firmware). Other chipsets are rejected, not overwritten.",
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=["on", "off", "status"],
        help="on = enable the popup, off = suppress it, status = read current state "
        "(omit for an interactive menu)",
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
    args = parser.parse_args(argv)

    if not args.command:
        args.command = _menu()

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
    while True:
        choice = read_line("Pick 1-3: ")
        if choice is None or not choice:
            return "status"
        if choice in ("1", "2", "3"):
            return {"1": "off", "2": "on", "3": "status"}[choice]
        print("Enter 1, 2 or 3.")



if __name__ == "__main__":
    sys.exit(main())
