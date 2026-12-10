"""BLE GATT transport for the Airoha RACE service (cross-platform via bleak).

Used on Windows/Linux, and as a macOS fallback. Requires the earbuds to be
advertising (out of the case, not connected to another host) so the RACE GATT
service is visible. Writes go to TX, replies arrive as notifications on RX.
"""

import asyncio

from bleak import BleakClient, BleakScanner

SERVICE = "5052494d-2dab-0341-6972-6f6861424c45"
TX = "43484152-2dab-3241-6972-6f6861424c45"
RX = "43484152-2dab-3141-6972-6f6861424c45"


class BleGattTransport:
    def __init__(self, address: str | None = None, name_filter: str | None = None):
        self.address = address
        self.name_filter = name_filter
        self.client: BleakClient | None = None
        self._buffer = bytearray()

    async def open(self, timeout: float = 20.0):
        if self.client and self.client.is_connected:
            return
        address = self.address or await self._discover()
        if not address:
            raise RuntimeError(
                "No earbuds with the RACE BLE service were found. Make sure they "
                "are out of the case, near this computer, and not connected to another device."
            )
        self.client = BleakClient(address, timeout=timeout)
        await self.client.connect()
        await self.client.start_notify(RX, self._on_notify)

    def _on_notify(self, _sender, data: bytearray):
        self._buffer.extend(bytes(data))

    async def _discover(self) -> str | None:
        found: dict[str, str] = {}

        def cb(device, adv):
            uuids = [str(u).lower() for u in (adv.service_uuids or [])]
            name = device.name or adv.local_name or ""
            # Airoha buds advertise RACE as service 0xFE07 (often unnamed) and
            # don't always include the GATT service UUID in the advertisement,
            # so match FE07 and an Apple vendor id as well as the service UUID.
            apple = 0x004C in (adv.manufacturer_data or {})
            if SERVICE in uuids or "0000fe07-0000-1000-8000-00805f9b34fb" in uuids or apple:
                found[device.address] = name

        async with BleakScanner(cb):
            await asyncio.sleep(10)

        if not found:
            return None

        # Verify each candidate actually exposes the RACE GATT service before
        # committing, so a nearby phone can't be mistaken for the earbuds.
        ordered = list(found.items())
        if self.name_filter:
            ordered.sort(key=lambda kv: self.name_filter.lower() not in kv[1].lower())
        for address, _name in ordered:
            try:
                async with BleakClient(address, timeout=10) as probe:
                    if SERVICE in [str(s.uuid).lower() for s in probe.services]:
                        return address
            except Exception:
                continue
        return None

    async def exchange(self, frame: bytes, wait: float = 1.5) -> bytes:
        """Write one frame, return everything the buds sent back within `wait`."""
        if not self.client or not self.client.is_connected:
            raise RuntimeError("BLE transport is not connected.")
        self._buffer.clear()
        await self.client.write_gatt_char(TX, frame, response=True)
        await asyncio.sleep(wait)
        return bytes(self._buffer)

    async def close(self):
        if self.client and self.client.is_connected:
            try:
                await self.client.stop_notify(RX)
            except Exception:
                pass
            await self.client.disconnect()
