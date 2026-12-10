"""Windows/Linux Bluetooth Classic RFCOMM transport for the RACE service.

RFCOMM is where the RACE channel lives (same as macOS). On Windows, Python's
socket module exposes AF_BLUETOOTH / BTPROTO_RFCOMM, so we can open the serial
channel directly and talk RACE — no FlyCC, no BLE. The earbuds must be paired
(they don't need to be connected first; opening the channel connects them).
"""

import asyncio
import socket
import time

RACE_CHANNEL = 21


class ClassicRfcommTransport:
    def __init__(self, address: str):
        self.address = address
        self._sock = None
        self._rx = bytearray()

    async def open(self, timeout: float = 20.0):
        if self._sock is not None:
            return
        addr = self.address.upper().replace("-", ":")
        # AF_BLUETOOTH is Windows/Linux only; fail clearly elsewhere.
        if not hasattr(socket, "AF_BLUETOOTH"):
            raise RuntimeError(
                "This system's Python has no Bluetooth sockets; use --transport ble."
            )
        sock = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
        sock.settimeout(timeout)
        deadline = time.time() + timeout
        last = None
        while time.time() < deadline:
            try:
                sock.connect((addr, RACE_CHANNEL))
                self._sock = sock
                sock.settimeout(0.2)
                return
            except OSError as exc:
                last = exc
                await asyncio.sleep(1.0)
        raise RuntimeError(
            "Could not open the RACE channel. Make sure the earbuds are paired, out of "
            "the case and not connected to your phone, then retry. "
            f"({last})"
        )

    async def exchange(self, frame: bytes, wait: float = 1.5) -> bytes:
        if self._sock is None:
            raise RuntimeError("RFCOMM transport is not open.")
        self._rx.clear()
        self._sock.sendall(frame)
        deadline = time.time() + wait
        while time.time() < deadline:
            try:
                chunk = self._sock.recv(4096)
            except socket.timeout:  # noqa: UP041
                continue
            except OSError:
                break
            if not chunk:
                break
            self._rx.extend(chunk)
        return bytes(self._rx)

    async def close(self):
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
