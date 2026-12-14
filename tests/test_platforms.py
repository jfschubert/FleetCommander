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


if __name__ == "__main__":
    unittest.main()
