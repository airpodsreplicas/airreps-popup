import io
import os
import unittest
from unittest import mock

from airreps_popup import __version__, banner


class BannerTests(unittest.TestCase):
    def test_unicode_banner_plain(self):
        out = banner.render_banner(color=False, unicode_ok=True)
        self.assertIn("█████╗", out)
        self.assertIn(f"v{__version__}", out)
        self.assertNotIn("\033[", out)

    def test_unicode_banner_lines_aligned(self):
        widths = {len(line) for line in banner.UNICODE_LOGO}
        self.assertEqual(len(widths), 1)
        self.assertLessEqual(next(iter(widths)), 80)

    def test_ascii_fallback_is_pure_ascii(self):
        out = banner.render_banner(color=False, unicode_ok=False)
        self.assertTrue(out.isascii())
        self.assertIn("POPUP & SERIAL TOOL", out)

    def test_color_banner_includes_ansi_escapes(self):
        out = banner.render_banner(color=True, unicode_ok=True)
        self.assertIn("\033[", out)
        self.assertIn("\033[0m", out)

    def test_no_color_env_disables_color(self):
        fake = mock.MagicMock()
        fake.isatty.return_value = True
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}, clear=False):
            self.assertFalse(banner._supports_color(fake))

    def test_cp1252_stream_falls_back_to_ascii(self):
        class NarrowStream(io.StringIO):
            encoding = "cp1252"

        stream = NarrowStream()
        banner.print_banner(stream=stream)
        text = stream.getvalue()
        self.assertTrue(text.isascii())
        self.assertIn("POPUP & SERIAL TOOL", text)


if __name__ == "__main__":
    unittest.main()
