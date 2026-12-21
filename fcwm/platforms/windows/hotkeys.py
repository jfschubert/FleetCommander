"""Global hotkeys on Windows (beta): RegisterHotKey on a thread of its own.

Same actions as on Linux (platforms/linux/kwin.py): switch profiles, cycle the windows of a stack
(bring the bottom one up, or with minimize_stacked: the others are minimized). Keys use the Qt
notation of the configuration: "Ctrl+Alt+Shift+I", "Meta+1", "Meta+Ctrl+Right".
"""
from __future__ import annotations

import ctypes
import functools
import logging
import re
import threading
import time
from ctypes import wintypes as wt
from types import SimpleNamespace

from . import api as w
from .api import _sig
from .previews import same_rect

log = logging.getLogger("fcwm")

MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000
WM_HOTKEY = 0x0312
PM_REMOVE = 0x0001
SW_MINIMIZE = 6
_MODS = {"ctrl": MOD_CONTROL, "control": MOD_CONTROL, "alt": MOD_ALT, "shift": MOD_SHIFT,
         "meta": MOD_WIN, "win": MOD_WIN}
_NAMED = {"space": 0x20, "return": 0x0D, "enter": 0x0D, "tab": 0x09, "esc": 0x1B, "escape": 0x1B,
          "backspace": 0x08, "delete": 0x2E, "del": 0x2E, "insert": 0x2D, "home": 0x24, "end": 0x23,
          "pgup": 0x21, "pageup": 0x21, "pgdown": 0x22, "pagedown": 0x22,
          "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28}


# -- Pure helpers (tested on every platform) ---------------------------------------------------
def parse_keys(text: str) -> tuple[int, int]:
    """'Ctrl+Alt+Shift+I' -> (modifier flags, virtual key). Raises ValueError for anything else."""
    parts = [p.strip() for p in str(text).split("+") if p.strip()]
    if not parts:
        raise ValueError("no key")
    *mods_txt, key = parts
    mods = 0
    for m in mods_txt:
        if m.lower() not in _MODS:
            raise ValueError(f"unknown modifier {m!r}")
        mods |= _MODS[m.lower()]
    k = key.lower()
    if len(key) == 1 and key.isalnum():
        vk = ord(key.upper())                    # A-Z and 0-9 have their ASCII codes
    elif re.fullmatch(r"f([1-9]|1[0-9]|2[0-4])", k):
        vk = 0x70 + int(k[1:]) - 1               # F1..F24
    elif k in _NAMED:
        vk = _NAMED[k]
    else:
        raise ValueError(f"unknown key {key!r}")
    return mods, vk


def plan_cycle(order: list, active_id, rect, eve, groups: list, sequence=None):
    """Which window to bring up next, and which ones to minimize.

    `order`: (window id, frame rect, is_eve) from the bottom to the top of the stacking order.
    `sequence`: the cycle order of the previous press. The stacking order changes with every
    activation, so the cycle keeps its own fixed order; it is reset when the members change.
    Returns (next id, ids to minimize, sequence), or None when no window fits."""
    group = next((g for g in groups if active_id in g), None)
    if group:
        members = [wid for wid, _, _ in order if wid in group]
    else:
        members = [wid for wid, r, e in order
                   if (eve is None or e == eve) and rect is not None and same_rect(r, rect)]
    if not members:
        return None
    if sequence and set(sequence) == set(members):
        members = list(sequence)
    if active_id in members and len(members) > 1:
        nxt = members[(members.index(active_id) + 1) % len(members)]
    else:
        nxt = members[0]
    minimize = [m for m in members if m != nxt] if group else []
    return nxt, minimize, members


# -- Win32 ------------------------------------------------------------------------------------
class MSG(ctypes.Structure):
    _fields_ = [("hwnd", wt.HWND), ("message", wt.UINT), ("wParam", wt.WPARAM),
                ("lParam", wt.LPARAM), ("time", wt.DWORD), ("pt", wt.POINT)]


@functools.cache
def _user32() -> SimpleNamespace:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    s = SimpleNamespace()
    s.RegisterHotKey = _sig(user32.RegisterHotKey, wt.BOOL, wt.HWND, ctypes.c_int, wt.UINT, wt.UINT)
    s.UnregisterHotKey = _sig(user32.UnregisterHotKey, wt.BOOL, wt.HWND, ctypes.c_int)
    s.PeekMessageW = _sig(user32.PeekMessageW, wt.BOOL, ctypes.POINTER(MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT)
    return s


class HotkeyListener:
    """Registers the hotkeys of `control.consts()` and runs their actions until `stop` is set.

    `control` is the AutoPlacer: consts() gives the hotkeys, on_hotkey(action) switches profiles,
    `reload` (an Event) asks for new bindings after a configuration change."""

    def __init__(self, backend, control, stop: threading.Event):
        self.backend, self.control, self.stop = backend, control, stop
        self._bound: dict[int, dict] = {}
        self._sequence: dict[str, list] = {}     # keys -> cycle order of the last presses

    def run(self) -> None:
        s = _user32()
        msg = MSG()
        s.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)       # creates this thread's message queue
        self._bind()
        while not self.stop.is_set():
            if self.control.reload.is_set():
                self.control.reload.clear()
                self._bind()
            while s.PeekMessageW(ctypes.byref(msg), None, WM_HOTKEY, WM_HOTKEY, PM_REMOVE):
                try:
                    self._fire(msg.wParam)
                except Exception as e:  # noqa: BLE001 – one failing action must not stop the others
                    log.warning("Hotkey: %s", e)
            time.sleep(0.05)
        for hid in list(self._bound):
            s.UnregisterHotKey(None, hid)
        self._bound.clear()

    def _bind(self) -> None:
        s = _user32()
        for hid in list(self._bound):
            s.UnregisterHotKey(None, hid)
        self._bound.clear()
        try:
            hotkeys = self.control.consts()["hotkeys"]
        except Exception as e:  # noqa: BLE001
            log.warning("Hotkeys: %s", e)
            return
        for n, h in enumerate(hotkeys, start=1):
            try:
                mods, vk = parse_keys(h["keys"])
            except ValueError as e:
                log.warning("Hotkey %s: %s", h.get("keys"), e)
                continue
            if s.RegisterHotKey(None, n, mods | MOD_NOREPEAT, vk):
                self._bound[n] = h
            else:
                log.warning("Hotkey %s is taken by another program", h["keys"])

    def _fire(self, hid: int) -> None:
        h = self._bound.get(hid)
        if not h:
            return
        action = h["action"]
        if action.startswith("profile"):
            self.control.on_hotkey(action)
        elif action in ("cycle-active", "cycle-rect"):
            self._cycle(action, h)

    def _cycle(self, action: str, h: dict) -> None:
        from .backend import Win32Backend, hwnd_of, window_id
        ctl = self.control.consts()
        # the Python patterns from the configuration: consts() holds the JavaScript form for KWin
        cap = self.control.app.cfg.caption_re
        cls = self.control.app.cfg.class_re

        def is_eve(win) -> bool:
            return bool(cap.search(win.caption)) and (cls is None or bool(cls.search(win.resource_class or "")))

        wins = list(reversed(self.backend.list_windows()))          # bottom -> top
        by_id = {x.id: x for x in wins}
        a = w.api()
        active_id = window_id(a.GetForegroundWindow())
        if action == "cycle-active":
            act = by_id.get(active_id)
            if act is None:
                return
            rect, eve = act.geometry.as_list(), is_eve(act)
        else:
            rect, eve = h["rect"], None
        order = [(x.id, x.geometry.as_list(), is_eve(x)) for x in wins]
        groups = ctl.get("minimize_groups") or []
        plan = plan_cycle(order, active_id, rect, eve, groups, self._sequence.get(h["keys"]))
        if plan is None:
            return
        nxt, minimize, self._sequence[h["keys"]] = plan
        log.info("Stack key %s: active=%s next=%s minimize=%s", h.get("keys"), active_id, nxt, minimize)
        Win32Backend._activate(hwnd_of(nxt))
        for wid in minimize:
            a.ShowWindow(hwnd_of(wid), SW_MINIMIZE)
