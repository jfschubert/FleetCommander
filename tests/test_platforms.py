import sys
import unittest

from fcwm import platforms
from fcwm.backends.base import Backend
from fcwm.geometry import Rect
from fcwm.monitors import Monitor
from fcwm.platforms.base import Platform


class _Backend(Backend):
    name = "fake"

    def list_windows(self):
        return []

    def apply(self, placements, focus=None, raise_ids=None):
        pass


class MinimalPlatform(Platform):
    """A new platform only has to provide windows and monitors."""

    def get_backend(self, name="auto"):
        return _Backend()

    def detect_monitors(self):
        return [Monitor("A", Rect(0, 0, 1920, 1080))]


class PlatformTest(unittest.TestCase):
    def test_optional_features_default_to_unavailable(self):
        p = MinimalPlatform()
        self.assertEqual(p.overlays(p.get_backend()), (None, None))
        self.assertFalse(p.titlebar_available())
        self.assertFalse(p.service_installed())
        self.assertFalse(p.service_active())
        self.assertIsNone(p.primary_output())
        self.assertEqual(p.cleanup(), {})
        with self.assertRaises(RuntimeError):
            p.service_restart()

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux only")
    def test_linux_platform(self):
        p = platforms.current()
        self.assertEqual(p.name, "linux")
        self.assertEqual(p.backend_names, ("auto", "kwin", "x11"))
        # overlays are KWin scripts and need the KWin listener
        self.assertEqual(p.overlays(_Backend()), (None, None))


class WindowsLogicTest(unittest.TestCase):
    """The Win32 bindings need Windows; the math and filters around them are tested everywhere."""

    def test_outer_rect_adds_invisible_borders(self):
        from fcwm.platforms.windows.backend import outer_rect
        # Windows 10/11: 7 px invisible border left/right/bottom, none on top
        window, frame = Rect(93, 100, 814, 607), Rect(100, 100, 800, 600)
        self.assertEqual(outer_rect(Rect(0, 0, 1920, 1080), window, frame), Rect(-7, 0, 1934, 1087))
        # no invisible borders (borderless EVE client): unchanged
        self.assertEqual(outer_rect(Rect(5, 6, 7, 8), frame, frame), Rect(5, 6, 7, 8))

    def test_candidates(self):
        from fcwm.platforms.windows import api
        from fcwm.platforms.windows.backend import is_candidate
        self.assertTrue(is_candidate(True, False, 0, "EVE - A"))
        self.assertFalse(is_candidate(False, False, 0, "EVE - A"))          # hidden
        self.assertFalse(is_candidate(True, True, 0, "EVE - A"))            # other virtual desktop
        self.assertFalse(is_candidate(True, False, 0, ""))                  # no title
        self.assertFalse(is_candidate(True, False, api.WS_EX_TOOLWINDOW, "Tool"))
        self.assertTrue(is_candidate(True, False, api.WS_EX_TOOLWINDOW | api.WS_EX_APPWINDOW, "App"))

    def test_names_and_ids(self):
        from fcwm.platforms.windows.backend import exe_name, hwnd_of, window_id
        from fcwm.platforms.windows.monitors import device_name, rect_of
        self.assertEqual(exe_name(r"C:\EVE\tq\bin64\exefile.exe"), "exefile.exe")
        self.assertEqual(hwnd_of(window_id(0x1A2B)), 0x1A2B)
        self.assertEqual(device_name("\\\\.\\DISPLAY2"), "DISPLAY2")

        class R:
            left, top, right, bottom = -1920, 0, 0, 1040
        self.assertEqual(rect_of(R), Rect(-1920, 0, 1920, 1040))

    def test_default_class_matches_eve(self):
        import re
        from fcwm.platforms.windows import WindowsPlatform
        self.assertTrue(re.match(WindowsPlatform.eve_class_regex, "exefile.exe"))
        self.assertEqual(WindowsPlatform.backend_names, ("auto", "win32"))


if __name__ == "__main__":
    unittest.main()
