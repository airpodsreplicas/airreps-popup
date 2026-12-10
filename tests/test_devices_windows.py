import unittest
from unittest import mock

from airreps_popup import devices_windows as dw

CSV = """\"FriendlyName\",\"InstanceId\"
\"Buster's AirPods Pro Tb 7\",\"BTHENUM\\{0000110b-0000-1000-8000-00805f9b34fb}_VID&0001004c_PID&2027\\7&1A2B3C4D&0&071131108190_C00000000\"
\"AirPods Max\",\"BTHENUM\\{0000110b-0000-1000-8000-00805f9b34fb}_VID&0001004c_PID&200a\\7&1A2B3C4D&0&4142A0307D38_C00000000\"
\"Magic Keyboard\",\"BTHENUM\\{00001124-0000-1000-8000-00805f9b34fb}_VID&0001004c_PID&0267\\7&1A2B3C4D&0&884D7CE63CE5_C00000000\"
"""


class ParseTest(unittest.TestCase):
    @mock.patch.object(dw, "_run_powershell", return_value=CSV)
    def test_extracts_real_addresses(self, _):
        found = {name: addr for addr, name in dw.list_paired_earbuds()}
        self.assertEqual(found["Buster's AirPods Pro Tb 7"], "07:11:31:10:81:90")
        self.assertEqual(found["AirPods Max"], "41:42:A0:30:7D:38")

    @mock.patch.object(dw, "_run_powershell", return_value=CSV)
    def test_prefers_earbud_names(self, _):
        with mock.patch("airreps_popup.devices_windows.read_line", return_value=None):
            self.assertEqual(dw.choose_address(), "07:11:31:10:81:90")


if __name__ == "__main__":
    unittest.main()
