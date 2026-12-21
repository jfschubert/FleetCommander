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

    @unittest.skipUnless(sys.platform == "win32", "imports the Win32 modules (ctypes.WINFUNCTYPE)")
    def test_preview_layout(self):
        from fcwm.platforms.windows.previews import hex_to_bgr, share_slice, sort_clients, tile_rects
        # 4 tiles on a 1000x600 area: 2x2, all inside the area, no overlaps
        rects = tile_rects(4, 1000, 600)
        self.assertEqual(len(rects), 4)
        self.assertEqual(len({(x, y) for x, y, _, _ in rects}), 4)
        for x, y, tw, th in rects:
            self.assertTrue(0 <= x and x + tw <= 1000 and 0 <= y and y + th <= 600)
        self.assertEqual(tile_rects(0, 1000, 600), [])
        self.assertEqual(len(tile_rects(3, 1000, 600, columns=3)), 3)
        self.assertEqual(share_slice(list("abcd"), [2, 2]), list("cd"))
        self.assertEqual(share_slice(list("abcd"), None), list("abcd"))
        # colors: #rrggbb -> COLORREF 0x00bbggrr
        self.assertEqual(hex_to_bgr("#ff8000"), 0x0080FF)
        self.assertIsNone(hex_to_bgr("red"))
        # order first (lowercase names), then alphabetical
        named = [("Zed", 1), ("Amy", 2), ("bob", 3)]
        self.assertEqual(sort_clients(named, ["bob", "zed"]), [3, 1, 2])
        from fcwm.platforms.windows.previews import same_rect
        self.assertTrue(same_rect([10, 20, 300, 400], [11, 19, 301, 400]))
        self.assertFalse(same_rect([10, 20, 300, 400], [10, 20, 300, 410]))
        from fcwm.platforms.windows.previews import fit_rect
        # 3149x2112 client into a 691x2000 box: full width, height from the ratio, centered vertically
        x, y, w, h = fit_rect(3149, 2112, 691, 2000)
        self.assertEqual((x, w), (0, 691))
        self.assertAlmostEqual(w / h, 3149 / 2112, delta=0.01)
        self.assertEqual(y, (2000 - h) // 2)
        # 16:9 into a square: letterboxed, centered
        self.assertEqual(fit_rect(1600, 900, 400, 400), (0, 87, 400, 225))

    @unittest.skipUnless(sys.platform == "win32", "imports the Win32 modules (ctypes.WINFUNCTYPE)")
    def test_hotkey_parsing(self):
        from fcwm.platforms.windows.hotkeys import MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, parse_keys
        self.assertEqual(parse_keys("Ctrl+Alt+Shift+I"), (MOD_CONTROL | MOD_ALT | MOD_SHIFT, ord("I")))
        self.assertEqual(parse_keys("Meta+1"), (MOD_WIN, ord("1")))
        self.assertEqual(parse_keys("Meta+Ctrl+Right"), (MOD_WIN | MOD_CONTROL, 0x27))
        self.assertEqual(parse_keys("F12"), (0, 0x7B))
        for bad in ("", "Hyper+A", "Ctrl+Nonsense"):
            with self.assertRaises(ValueError):
                parse_keys(bad)

    @unittest.skipUnless(sys.platform == "win32", "imports the Win32 modules (ctypes.WINFUNCTYPE)")
    def test_stack_cycle(self):
        from fcwm.platforms.windows.hotkeys import plan_cycle
        r = [0, 0, 100, 100]
        # bottom to top; a, b, c stacked on the same rectangle, d elsewhere
        order = [("a", r, True), ("d", [500, 0, 100, 100], True), ("b", r, True), ("c", r, True)]
        # without minimizing: the bottom-most member comes up
        self.assertEqual(plan_cycle(order, "x", r, True, [])[:2], ("a", []))
        # with a minimize group: the next member comes up, the others are minimized
        groups = [["a", "b", "c"]]
        self.assertEqual(plan_cycle(order, "a", None, None, groups)[:2], ("b", ["a", "c"]))
        self.assertEqual(plan_cycle(order, "c", None, None, groups)[:2], ("a", ["b", "c"]))
        # nothing on that rectangle
        self.assertIsNone(plan_cycle(order, "x", [9, 9, 9, 9], None, []))

    @unittest.skipUnless(sys.platform == "win32", "imports the Win32 modules (ctypes.WINFUNCTYPE)")
    def test_stack_cycle_keeps_its_order(self):
        from fcwm.platforms.windows.hotkeys import plan_cycle
        groups = [["a", "b", "c", "d"]]
        stack = ["a", "b", "c", "d"]          # bottom -> top; minimized windows keep their place
        active, seq, seen = "d", None, []
        for _ in range(8):
            order = [(w, [0, 0, 1, 1], True) for w in stack]
            nxt, _, seq = plan_cycle(order, active, None, None, groups, seq)
            seen.append(nxt)
            stack = [w for w in stack if w != nxt] + [nxt]   # activation raises the window
            active = nxt
        self.assertEqual(seen, ["a", "b", "c", "d", "a", "b", "c", "d"])

    def test_default_class_matches_eve(self):
        import re
        from fcwm.platforms.windows import WindowsPlatform
        self.assertTrue(re.match(WindowsPlatform.eve_class_regex, "exefile.exe"))
        self.assertEqual(WindowsPlatform.backend_names, ("auto", "win32"))


if __name__ == "__main__":
    unittest.main()
