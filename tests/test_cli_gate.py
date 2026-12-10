import argparse
import asyncio
import unittest
from unittest import mock

import airreps_popup
from airreps_popup import protocol


class FakeTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.sent = []
        self.closed = False

    async def open(self):
        pass

    async def exchange(self, frame, wait=0.8):
        self.sent.append(frame)
        return self.responses.pop(0) if self.responses else b""

    async def close(self):
        self.closed = True


class CompatibilityGateTests(unittest.TestCase):
    def test_serial_write_blocked_on_non_yfy_device(self):
        # 1) check_device -> empty, 2) read_settings -> non-YFY garbage
        tr = FakeTransport([b"", b"not-yfy"])
        args = argparse.Namespace(
            command="serial",
            value="NEW1234567",
            transport="rfcomm",
            address="07:11:31:10:81:90",
            name=None,
        )
        with mock.patch.object(airreps_popup, "make_transport", return_value=tr):
            rc = asyncio.run(airreps_popup._run(args))
        self.assertEqual(rc, 2)
        self.assertTrue(tr.closed)
        # Must NEVER send an NVKEY write frame when compatibility check fails.
        self.assertFalse(
            any(len(f) >= 6 and f[4] == 0x01 and f[5] == 0x0A for f in tr.sent)
        )

    def test_serial_read_runs_after_yfy_gate_passes(self):
        yfy_settings = bytes.fromhex(
            "055b290000210a010000020102020101500001010101014b4b2001000101000000"
            "ffffff01ffff0200ffff0000"
        )
        sn_resp = bytes.fromhex("055b0e00000a0a00443439394d5146475131")
        tr = FakeTransport([b"", yfy_settings, sn_resp])
        args = argparse.Namespace(
            command="serial",
            value=None,
            transport="rfcomm",
            address="07:11:31:10:81:90",
            name=None,
        )
        with mock.patch.object(airreps_popup, "make_transport", return_value=tr):
            rc = asyncio.run(airreps_popup._run(args))
        self.assertEqual(rc, 0)
        self.assertEqual(tr.sent[1], protocol.read_settings_frame())
        self.assertEqual(tr.sent[2], protocol.read_nvkey_frame(protocol.SERIAL_NVKEY))


if __name__ == "__main__":
    unittest.main()
