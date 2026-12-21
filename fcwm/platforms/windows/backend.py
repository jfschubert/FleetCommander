"""Window backend for Windows (Win32 via ctypes).

- Windows: top-level windows that are visible, not cloaked (other virtual desktops, suspended
  UWP apps) and not tool windows. The "class" is the program file (`exefile.exe` for EVE).
- Geometry is the visible frame (DWM extended frame bounds): Windows 10/11 windows have invisible
  resize borders around it, which are added back when moving, so cells line up without gaps.
- Raising uses the z-order only; activating attaches to the foreground thread's input, because
  Windows refuses SetForegroundWindow to background processes otherwise. No synthetic key presses.
- Listener: the polling default of Backend (window events via WinEvent hooks come later).
"""
from __future__ import annotations

import ctypes
import logging
import ntpath
from ctypes import wintypes as wt

from ...backends.base import Backend, Placement, Window
from ...geometry import Rect
from ...i18n import FcwmError
from ...monitors import Monitor
from . import api as w
from .monitors import device_name, list_monitors, monitor_info, rect_of

log = logging.getLogger("fcwm")


# -- Pure helpers (tested on every platform) -------------------------------------------------
def window_id(hwnd: int) -> str:
    return f"0x{hwnd:x}"


def hwnd_of(window_id_: str) -> int:
    return int(window_id_, 0)


def exe_name(path: str) -> str:
    r"""C:\EVE\tq\bin64\exefile.exe -> exefile.exe"""
    return ntpath.basename(path)


def outer_rect(target: Rect, window: Rect, frame: Rect) -> Rect:
    """Rectangle for SetWindowPos so that the *visible* frame ends up at `target`.

    `window` is GetWindowRect (with the invisible borders), `frame` the visible part."""
    left, top = frame.x - window.x, frame.y - window.y
    right = (window.x + window.w) - (frame.x + frame.w)
    bottom = (window.y + window.h) - (frame.y + frame.h)
    return Rect(target.x - left, target.y - top, target.w + left + right, target.h + top + bottom)


def is_candidate(visible: bool, cloaked: bool, exstyle: int, title: str) -> bool:
    """Windows that can be placed: visible, on the current desktop, with a title, no tool windows."""
    if not visible or cloaked or not title:
        return False
    return not (exstyle & w.WS_EX_TOOLWINDOW) or bool(exstyle & w.WS_EX_APPWINDOW)


# -- Win32 queries ----------------------------------------------------------------------------
def _title(hwnd) -> str:
    a = w.api()
    n = a.GetWindowTextLengthW(hwnd)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)
    a.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def _cloaked(hwnd) -> bool:
    val = wt.DWORD()
    ok = w.api().DwmGetWindowAttribute(hwnd, w.DWMWA_CLOAKED, ctypes.byref(val), ctypes.sizeof(val)) == 0
    return ok and val.value != 0


def _window_rect(hwnd) -> Rect:
    r = wt.RECT()
    w.api().GetWindowRect(hwnd, ctypes.byref(r))
    return rect_of(r)


def _frame_rect(hwnd) -> Rect:
    """Visible frame; falls back to the window rectangle without DWM."""
    r = wt.RECT()
    if w.api().DwmGetWindowAttribute(hwnd, w.DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(r), ctypes.sizeof(r)) == 0:
        return rect_of(r)
    return _window_rect(hwnd)


def _pid(hwnd) -> int:
    pid = wt.DWORD()
    w.api().GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


_exe_cache: dict[int, str] = {}


def _exe(pid: int) -> str:
    if pid in _exe_cache:
        return _exe_cache[pid]
    a, name = w.api(), ""
    h = a.OpenProcess(w.PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if h:
        try:
            size = wt.DWORD(1024)
            buf = ctypes.create_unicode_buffer(size.value)
            if a.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                name = exe_name(buf.value)
        finally:
            a.CloseHandle(h)
    if len(_exe_cache) > 512:
        _exe_cache.clear()
    _exe_cache[pid] = name
    return name


def _output(hwnd) -> str | None:
    info = monitor_info(w.api().MonitorFromWindow(hwnd, w.MONITOR_DEFAULTTONEAREST))
    return device_name(info.szDevice) if info else None


def _window(hwnd) -> Window:
    pid = _pid(hwnd)
    return Window(window_id(hwnd), _title(hwnd), _exe(pid), pid, _frame_rect(hwnd),
                  output=_output(hwnd), transient=bool(w.api().GetWindow(hwnd, w.GW_OWNER)))


class Win32Backend(Backend):
    name = "win32"
    sets_frame_geometry = True      # we place the visible frame (see outer_rect)
    listener_features = ("hotkeys",)

    def listen(self, on_event, stop, interval: float = 2.0, control=None) -> None:
        """Polling of the windows (base class) plus, with a control object, the global hotkeys."""
        if control is not None:
            import threading
            from .hotkeys import HotkeyListener
            threading.Thread(target=HotkeyListener(self, control, stop).run,
                             name="fcwm-hotkeys", daemon=True).start()
        super().listen(on_event, stop, interval, control)

    def list_windows(self) -> list[Window]:
        a, found = w.api(), []

        @w.WNDENUMPROC
        def collect(hwnd, _lparam):
            if is_candidate(bool(a.IsWindowVisible(hwnd)), _cloaked(hwnd),
                            a.GetWindowLongW(hwnd, w.GWL_EXSTYLE), _title(hwnd)):
                found.append(hwnd)
            return True

        a.EnumWindows(collect, 0)
        return [_window(h) for h in found]

    def screens(self) -> list[Monitor] | None:
        return list_monitors() or None

    def apply(self, placements: list[Placement], focus: Window | None = None,
              raise_ids: list[str] | None = None, minimize_ids: list[str] | None = None) -> None:
        a, missing = w.api(), 0
        for p in placements:
            hwnd = hwnd_of(p.window.id)
            if not a.IsWindow(hwnd):
                missing += 1
                continue
            self._move(hwnd, p.rect)
        for wid in minimize_ids or []:
            if a.IsWindow(hwnd_of(wid)):
                a.ShowWindow(hwnd_of(wid), w.SW_MINIMIZE)
        flags = w.SWP_NOMOVE | w.SWP_NOSIZE | w.SWP_NOACTIVATE
        for wid in raise_ids or []:          # in order: the last one ends up on top
            a.SetWindowPos(hwnd_of(wid), w.HWND_TOP, 0, 0, 0, 0, flags)
        if focus:
            self._activate(hwnd_of(focus.id))
        if missing:
            raise FcwmError("windows_gone", n=missing)

    @staticmethod
    def _move(hwnd, target: Rect) -> None:
        a = w.api()
        if a.IsIconic(hwnd) or a.IsZoomed(hwnd):
            a.ShowWindow(hwnd, w.SW_RESTORE)
        flags = w.SWP_NOZORDER | w.SWP_NOACTIVATE | w.SWP_NOOWNERZORDER
        # Twice at most: moving to a monitor with another scale makes the window resize itself
        # (WM_DPICHANGED) and changes its invisible borders.
        for _ in range(2):
            r = outer_rect(target, _window_rect(hwnd), _frame_rect(hwnd))
            a.SetWindowPos(hwnd, None, r.x, r.y, r.w, r.h, flags)
            if _frame_rect(hwnd) == target:
                return
        log.debug("win32: %s ended up at %s instead of %s", window_id(hwnd), _frame_rect(hwnd), target)

    @staticmethod
    def _activate(hwnd) -> None:
        a = w.api()
        if a.IsIconic(hwnd):
            a.ShowWindow(hwnd, w.SW_RESTORE)
        if a.SetForegroundWindow(hwnd):
            return
        # Background processes may not take the focus; sharing the foreground thread's input does.
        fg_thread = a.GetWindowThreadProcessId(a.GetForegroundWindow(), None)
        me = a.GetCurrentThreadId()
        if fg_thread and fg_thread != me and a.AttachThreadInput(me, fg_thread, True):
            try:
                a.BringWindowToTop(hwnd)
                a.SetForegroundWindow(hwnd)
            finally:
                a.AttachThreadInput(me, fg_thread, False)
