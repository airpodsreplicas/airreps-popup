"""macOS Bluetooth Classic RFCOMM transport for the RACE service.

RFCOMM is where the RACE channel actually lives, and it works even while the
earbuds are already paired/connected to the Mac (unlike BLE, where they stop
advertising). Uses the IOBluetooth framework through pyobjc, which ships with
the macOS system Python.

macOS only. On other platforms use the BLE transport.
"""

import time

try:
    import IOBluetooth
    import objc
    from Foundation import NSData, NSDate, NSObject, NSRunLoop
except Exception as exc:  # pragma: no cover - import guarded at runtime
    raise RuntimeError(
        "The macOS Bluetooth framework is unavailable. On Windows use --transport ble."
    ) from exc

# RFCOMM channel carrying the Airoha RACE service (fixed on these earbuds).
RACE_CHANNEL = 21


def _pump(seconds: float):
    end = time.time() + seconds
    while time.time() < end:
        NSRunLoop.currentRunLoop().runUntilDate_(
            NSDate.dateWithTimeIntervalSinceNow_(0.05)
        )


class _ChannelDelegate(NSObject):
    """Feeds received bytes into the transport; kept alive for the whole session."""

    def init(self):
        instance = objc.super(_ChannelDelegate, self).init()
        if instance is None:
            return None
        instance._rx = bytearray()
        return instance

    def rfcommChannelData_data_length_(self, channel, ptr, length):
        self._rx.extend(bytes(ptr)[:length])

    def rfcommChannelClosed_(self, channel):
        pass


class ClassicRfcommTransport:
    def __init__(self, address: str):
        self.address = address
        self._channel = None
        self._delegate = None

    async def open(self, timeout: float = 20.0):
        if self._channel and self._channel.isOpen():
            return
        device = IOBluetooth.IOBluetoothDevice.deviceWithAddressString_(self.address)
        if device is None:
            raise RuntimeError(f"No paired device at {self.address}.")

        if not device.isConnected():
            print("Earbuds aren't connected — waking them (make sure they're out of the case)…")
            device.openConnection()
            deadline = time.time() + 12
            while time.time() < deadline and not device.isConnected():
                _pump(0.25)
            if not device.isConnected():
                raise RuntimeError(
                    "The earbuds didn't connect. Take them out of the case, make sure "
                    "they're near the Mac and not connected to your phone, then retry."
                )

        delegate = _ChannelDelegate.alloc().init()
        self._delegate = delegate
        # RFCOMM is exclusive and the first open often races; retry briefly.
        deadline = time.time() + timeout
        while time.time() < deadline:
            _status, channel = device.openRFCOMMChannelSync_withChannelID_delegate_(
                None, RACE_CHANNEL, delegate
            )
            if channel and channel.isOpen():
                channel.setDelegate_(delegate)
                self._channel = channel
                return
            if channel:
                try:
                    channel.closeChannel()
                except Exception:
                    pass
            _pump(1.0)
        raise RuntimeError(
            "Could not open the RACE channel. Make sure the earbuds are paired and "
            "connected to this Mac (out of the case), then try again."
        )

    async def exchange(self, frame: bytes, wait: float = 1.5) -> bytes:
        if not self._channel or not self._channel.isOpen():
            raise RuntimeError("RFCOMM transport is not open.")
        self._delegate._rx.clear()
        data = NSData.dataWithBytes_length_(frame, len(frame))
        self._channel.writeSync_length_(data, len(frame))
        _pump(wait)
        return bytes(self._delegate._rx)

    async def close(self):
        if self._channel and self._channel.isOpen():
            try:
                self._channel.closeChannel()
            except Exception:
                pass
