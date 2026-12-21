"""Win32 calls via ctypes (no pywin32 dependency).

`api()` loads the DLLs on first use, so this module can be imported on any system – only
calling into it needs Windows. All coordinates are physical pixels: the process declares
itself per-monitor DPI aware (enable_dpi_awareness) before it asks for any of them.
"""
from __future__ import annotations

import ctypes
import functools
from ctypes import wintypes as wt
from types import SimpleNamespace

# Window styles / messages / flags
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
GW_OWNER = 4
SW_RESTORE = 9
SW_MINIMIZE = 6
SWP_NOSIZE, SWP_NOMOVE, SWP_NOZORDER, SWP_NOACTIVATE, SWP_NOOWNERZORDER = 0x1, 0x2, 0x4, 0x10, 0x200
HWND_TOP = 0
MONITOR_DEFAULTTONEAREST = 2
MONITORINFOF_PRIMARY = 1
MDT_EFFECTIVE_DPI = 0
DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_CLOAKED = 14
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
PROCESS_PER_MONITOR_DPI_AWARE = 2

# stdcall callbacks; CFUNCTYPE elsewhere only keeps the module importable (tests on Linux)
_FUNCTYPE = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)
WNDENUMPROC = _FUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
MONITORENUMPROC = _FUNCTYPE(wt.BOOL, wt.HMONITOR, wt.HDC, ctypes.POINTER(wt.RECT), wt.LPARAM)


class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT),
                ("dwFlags", wt.DWORD), ("szDevice", wt.WCHAR * 32)]


class DISPLAY_DEVICEW(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("DeviceName", wt.WCHAR * 32), ("DeviceString", wt.WCHAR * 128),
                ("StateFlags", wt.DWORD), ("DeviceID", wt.WCHAR * 128), ("DeviceKey", wt.WCHAR * 128)]


def _sig(fn, restype, *argtypes):
    fn.restype, fn.argtypes = restype, list(argtypes)
    return fn


@functools.cache
def api() -> SimpleNamespace:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    dwmapi = ctypes.WinDLL("dwmapi")
    try:
        shcore = ctypes.WinDLL("shcore")
    except OSError:          # before Windows 8.1
        shcore = None
    a = SimpleNamespace(user32=user32, shcore=shcore)
    a.EnumWindows = _sig(user32.EnumWindows, wt.BOOL, WNDENUMPROC, wt.LPARAM)
    a.IsWindowVisible = _sig(user32.IsWindowVisible, wt.BOOL, wt.HWND)
    a.IsIconic = _sig(user32.IsIconic, wt.BOOL, wt.HWND)
    a.IsZoomed = _sig(user32.IsZoomed, wt.BOOL, wt.HWND)
    a.IsWindow = _sig(user32.IsWindow, wt.BOOL, wt.HWND)
    a.GetWindowTextLengthW = _sig(user32.GetWindowTextLengthW, ctypes.c_int, wt.HWND)
    a.GetWindowTextW = _sig(user32.GetWindowTextW, ctypes.c_int, wt.HWND, wt.LPWSTR, ctypes.c_int)
    a.GetWindowLongW = _sig(user32.GetWindowLongW, wt.LONG, wt.HWND, ctypes.c_int)
    a.GetWindow = _sig(user32.GetWindow, wt.HWND, wt.HWND, wt.UINT)
    a.GetWindowRect = _sig(user32.GetWindowRect, wt.BOOL, wt.HWND, ctypes.POINTER(wt.RECT))
    a.GetWindowThreadProcessId = _sig(user32.GetWindowThreadProcessId, wt.DWORD, wt.HWND,
                                      ctypes.POINTER(wt.DWORD))
    a.SetWindowPos = _sig(user32.SetWindowPos, wt.BOOL, wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
                          ctypes.c_int, ctypes.c_int, wt.UINT)
    a.ShowWindow = _sig(user32.ShowWindow, wt.BOOL, wt.HWND, ctypes.c_int)
    a.GetForegroundWindow = _sig(user32.GetForegroundWindow, wt.HWND)
    a.SetForegroundWindow = _sig(user32.SetForegroundWindow, wt.BOOL, wt.HWND)
    a.BringWindowToTop = _sig(user32.BringWindowToTop, wt.BOOL, wt.HWND)
    a.AttachThreadInput = _sig(user32.AttachThreadInput, wt.BOOL, wt.DWORD, wt.DWORD, wt.BOOL)
    a.MonitorFromWindow = _sig(user32.MonitorFromWindow, wt.HMONITOR, wt.HWND, wt.DWORD)
    a.EnumDisplayMonitors = _sig(user32.EnumDisplayMonitors, wt.BOOL, wt.HDC, ctypes.POINTER(wt.RECT),
                                 MONITORENUMPROC, wt.LPARAM)
    a.GetMonitorInfoW = _sig(user32.GetMonitorInfoW, wt.BOOL, wt.HMONITOR, ctypes.POINTER(MONITORINFOEXW))
    a.EnumDisplayDevicesW = _sig(user32.EnumDisplayDevicesW, wt.BOOL, wt.LPCWSTR, wt.DWORD,
                                 ctypes.POINTER(DISPLAY_DEVICEW), wt.DWORD)
    a.GetCurrentThreadId = _sig(kernel32.GetCurrentThreadId, wt.DWORD)
    a.OpenProcess = _sig(kernel32.OpenProcess, wt.HANDLE, wt.DWORD, wt.BOOL, wt.DWORD)
    a.CloseHandle = _sig(kernel32.CloseHandle, wt.BOOL, wt.HANDLE)
    a.QueryFullProcessImageNameW = _sig(kernel32.QueryFullProcessImageNameW, wt.BOOL, wt.HANDLE, wt.DWORD,
                                        wt.LPWSTR, ctypes.POINTER(wt.DWORD))
    a.DwmGetWindowAttribute = _sig(dwmapi.DwmGetWindowAttribute, ctypes.c_long, wt.HWND, wt.DWORD,
                                   ctypes.c_void_p, wt.DWORD)
    if shcore is not None:
        a.GetDpiForMonitor = _sig(shcore.GetDpiForMonitor, ctypes.c_long, wt.HMONITOR, ctypes.c_int,
                                  ctypes.POINTER(wt.UINT), ctypes.POINTER(wt.UINT))
    return a


def enable_dpi_awareness() -> None:
    """Per-monitor DPI awareness: window and monitor coordinates in physical pixels everywhere.
    Must happen before the first coordinate call; errors (already set) are harmless."""
    a = api()
    try:
        fn = a.user32.SetProcessDpiAwarenessContext
        fn.restype, fn.argtypes = wt.BOOL, [ctypes.c_void_p]
        if fn(ctypes.c_void_p(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)):
            return
    except AttributeError:   # before Windows 10 1703
        pass
    if a.shcore is not None:
        a.shcore.SetProcessDpiAwareness(PROCESS_PER_MONITOR_DPI_AWARE)
