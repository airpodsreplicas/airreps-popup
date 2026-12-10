import unittest

from airreps_popup import protocol


class FrameTests(unittest.TestCase):
    def test_read_settings_frame_bytes(self):
        self.assertEqual(
            protocol.read_settings_frame().hex(), "055a030000210a"
        )

    def test_set_popup_off_frame_bytes(self):
        # suppress=True -> id 3, value 1
        self.assertEqual(
            protocol.set_popup_frame(True).hex(), "055a080000210f0300000100"
        )

    def test_set_popup_on_frame_bytes(self):
        self.assertEqual(
            protocol.set_popup_frame(False).hex(), "055a080000210f0300000000"
        )


class ParseTests(unittest.TestCase):
    SAMPLE = bytes.fromhex(
        "055b290000210a010000020102020101500001010101014b4b2001000101000000"
        "ffffff01ffff0200ffff0000"
    )

    def test_popup_on_when_id3_zero(self):
        self.assertTrue(protocol.parse_popup_state(self.SAMPLE))

    def test_popup_off_when_id3_one(self):
        modified = bytearray(self.SAMPLE)
        # payload starts at 6; setting id equals payload index -> frame index 6+3
        modified[9] = 1
        self.assertFalse(protocol.parse_popup_state(bytes(modified)))

    def test_absent_returns_none(self):
        self.assertIsNone(protocol.parse_popup_state(b"garbage"))

    def test_ack_parsed(self):
        ack = bytes.fromhex("055b070000210f03010000")
        self.assertEqual(protocol.parse_set_ack(ack), 3)


if __name__ == "__main__":
    unittest.main()


class SerialTests(unittest.TestCase):
    def test_read_nvkey_frame(self):
        self.assertEqual(protocol.read_nvkey_frame(0xFB01).hex(), "055a0600000a01fbe803")

    def test_write_nvkey_frame(self):
        f = protocol.write_nvkey_frame(0xFB01, b"ABC")
        self.assertEqual(f.hex(), "055a0700010a01fb414243")

    def test_parse_nvkey(self):
        resp = bytes.fromhex("055b0e00000a0a00443439394d5146475131")
        self.assertEqual(protocol.parse_nvkey(resp), b"D499MQFGQ1")

    def test_parse_peer(self):
        resp = bytes.fromhex("055b0400000d0506")
        self.assertEqual(protocol.parse_peer(resp), (5, 6))

    def test_write_ok(self):
        self.assertTrue(protocol.parse_write_ok(bytes.fromhex("055b0300010a00")))
