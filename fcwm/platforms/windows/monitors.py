"""Monitors on Windows: EnumDisplayMonitors + GetMonitorInfo (position, work area without the
taskbar, primary flag), GetDpiForMonitor (scale) and EnumDisplayDevices (model name)."""
from __future__ import annotations

import ctypes
from ctypes import wintypes as wt

from ...geometry import Rect
from ...i18n import FcwmError
from ...monitors import Monitor
from . import api as w

GENERIC_NAMES = ("generic pnp monitor", "generic non-pnp monitor", "")


def rect_of(r) -> Rect:
    """RECT (left, top, right, bottom) -> Rect."""
    return Rect(r.left, r.top, r.right - r.left, r.bottom - r.top)


def device_name(sz: str) -> str:
    r"""\\.\DISPLAY1 -> DISPLAY1 (the name used as `output:` in the configuration)."""
    return sz[4:] if sz.startswith("\\\\.\\") else sz


def monitor_info(hmon) -> w.MONITORINFOEXW | None:
    info = w.MONITORINFOEXW()
    info.cbSize = ctypes.sizeof(info)
    return info if w.api().GetMonitorInfoW(hmon, ctypes.byref(info)) else None


def _scale(hmon) -> float:
    a = w.api()
    if a.shcore is None:
        return 1.0
    x, y = wt.UINT(), wt.UINT()
    if a.GetDpiForMonitor(hmon, w.MDT_EFFECTIVE_DPI, ctypes.byref(x), ctypes.byref(y)) != 0:
        return 1.0
    return x.value / 96


def _model(device: str) -> str:
    """Monitor name from the display driver ("DELL G3223Q"), "" for generic entries."""
    dd = w.DISPLAY_DEVICEW()
    dd.cb = ctypes.sizeof(dd)
    if not w.api().EnumDisplayDevicesW(device, 0, ctypes.byref(dd), 0):
        return ""
    name = dd.DeviceString.strip()
    return "" if name.casefold() in GENERIC_NAMES else name


def list_monitors() -> list[Monitor]:
    """All monitors, sorted left to right (then top to bottom)."""
    handles = []

    @w.MONITORENUMPROC
    def collect(hmon, _hdc, _rect, _lparam):
        handles.append(hmon)
        return True

    w.api().EnumDisplayMonitors(None, None, collect, 0)
    mons = []
    for hmon in handles:
        info = monitor_info(hmon)
        if info is None:
            continue
        mons.append(Monitor(
            name=device_name(info.szDevice),
            geometry=rect_of(info.rcMonitor),
            scale=_scale(hmon),
            primary=bool(info.dwFlags & w.MONITORINFOF_PRIMARY),
            workarea=rect_of(info.rcWork),
            model=_model(info.szDevice),
        ))
    return sorted(mons, key=lambda m: (m.geometry.x, m.geometry.y))


def detect_monitors() -> list[Monitor]:
    mons = list_monitors()
    if not mons:
        raise FcwmError("no_monitors_detected", errors="EnumDisplayMonitors")
    return mons
