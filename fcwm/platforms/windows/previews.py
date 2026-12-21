"""Client previews on Windows (beta): live DWM thumbnails of the EVE clients in the preview areas.

Each preview area is a borderless, topmost tool window that never takes the focus. In it, one DWM
thumbnail per client – rendered by the compositor itself, no screen capture – with the character name
underneath. A click on a tile activates that client.

Supported: modes "all" and "hidden" (every client is shown, not only the covered ones yet), `order`,
`share`, `columns`, the name colors of the characters. Not yet: the strips on stacks, and
`show: eve` (the areas are always visible).

The windows belong to one thread with its own message loop; `show()` and `clear()` only post to it.
"""
from __future__ import annotations

import ctypes
import functools
import logging
import math
import threading
from ctypes import wintypes as wt
from types import SimpleNamespace

from . import api as w
from .api import _sig

log = logging.getLogger("fcwm")

# -- Constants ---------------------------------------------------------------------------------
WM_APP = 0x8000
MSG_REBUILD = WM_APP + 1
MSG_CLEAR = WM_APP + 2
WM_TIMER = 0x0113
WM_PAINT = 0x000F
WM_LBUTTONDOWN = 0x0201
WS_POPUP = 0x80000000
WS_VISIBLE = 0x10000000
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
HWND_TOPMOST = -1
SW_SHOWNOACTIVATE = 4
TRANSPARENT = 1
DEFAULT_GUI_FONT = 17
DT_SINGLELINE, DT_VCENTER, DT_NOPREFIX, DT_END_ELLIPSIS = 0x20, 0x4, 0x800, 0x8000
DWM_TNP_RECTDESTINATION, DWM_TNP_OPACITY, DWM_TNP_VISIBLE = 0x1, 0x4, 0x8
TIMER_ID = 1
REFRESH_MS = 2000
LABEL_H = 18          # height of the name strip under each tile (as in the Linux overlay)
GAP = 4
MARGIN = 4
COLOR_BG = 0x000000
COLOR_TILE = 0x1C1C1C
COLOR_ACTIVE = 0x5E4A2E    # BGR of #2e4a5e
COLOR_TEXT = 0xC9C9C9
COLOR_TEXT_ACTIVE = 0xFFFFFF
COLOR_EMPTY = 0x6A6A6A

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("style", wt.UINT), ("lpfnWndProc", WNDPROC),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE),
                ("hIcon", wt.HANDLE), ("hCursor", wt.HANDLE), ("hbrBackground", wt.HANDLE),
                ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR), ("hIconSm", wt.HANDLE)]


class PAINTSTRUCT(ctypes.Structure):
    _fields_ = [("hdc", wt.HDC), ("fErase", wt.BOOL), ("rcPaint", wt.RECT), ("fRestore", wt.BOOL),
                ("fIncUpdate", wt.BOOL), ("rgbReserved", ctypes.c_byte * 32)]


class DWM_THUMBNAIL_PROPERTIES(ctypes.Structure):
    _fields_ = [("dwFlags", wt.DWORD), ("rcDestination", wt.RECT), ("rcSource", wt.RECT),
                ("opacity", ctypes.c_ubyte), ("fVisible", wt.BOOL), ("fSourceClientAreaOnly", wt.BOOL)]


@functools.cache
def _dll() -> SimpleNamespace:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32")
    dwmapi = ctypes.WinDLL("dwmapi")
    kernel32 = ctypes.WinDLL("kernel32")
    s = SimpleNamespace()
    s.GetModuleHandleW = _sig(kernel32.GetModuleHandleW, wt.HMODULE, wt.LPCWSTR)
    s.RegisterClassExW = _sig(user32.RegisterClassExW, wt.ATOM, ctypes.POINTER(WNDCLASSEXW))
    s.DefWindowProcW = _sig(user32.DefWindowProcW, LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
    s.CreateWindowExW = _sig(user32.CreateWindowExW, wt.HWND, wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD,
                             ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU,
                             wt.HINSTANCE, wt.LPVOID)
    s.DestroyWindow = _sig(user32.DestroyWindow, wt.BOOL, wt.HWND)
    s.BeginPaint = _sig(user32.BeginPaint, wt.HDC, wt.HWND, ctypes.POINTER(PAINTSTRUCT))
    s.EndPaint = _sig(user32.EndPaint, wt.BOOL, wt.HWND, ctypes.POINTER(PAINTSTRUCT))
    s.GetClientRect = _sig(user32.GetClientRect, wt.BOOL, wt.HWND, ctypes.POINTER(wt.RECT))
    s.FillRect = _sig(user32.FillRect, ctypes.c_int, wt.HDC, ctypes.POINTER(wt.RECT), wt.HANDLE)
    s.DrawTextW = _sig(user32.DrawTextW, ctypes.c_int, wt.HDC, wt.LPCWSTR, ctypes.c_int,
                       ctypes.POINTER(wt.RECT), wt.UINT)
    s.SetTimer = _sig(user32.SetTimer, ctypes.c_size_t, wt.HWND, ctypes.c_size_t, wt.UINT, ctypes.c_void_p)
    s.InvalidateRect = _sig(user32.InvalidateRect, wt.BOOL, wt.HWND, ctypes.c_void_p, wt.BOOL)
    s.PeekMessageW = _sig(user32.PeekMessageW, wt.BOOL, ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT)
    s.GetMessageW = _sig(user32.GetMessageW, ctypes.c_int, ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT)
    s.TranslateMessage = _sig(user32.TranslateMessage, wt.BOOL, ctypes.POINTER(wt.MSG))
    s.DispatchMessageW = _sig(user32.DispatchMessageW, LRESULT, ctypes.POINTER(wt.MSG))
    s.PostThreadMessageW = _sig(user32.PostThreadMessageW, wt.BOOL, wt.DWORD, wt.UINT, wt.WPARAM, wt.LPARAM)
    s.CreateSolidBrush = _sig(gdi32.CreateSolidBrush, wt.HANDLE, wt.DWORD)
    s.DeleteObject = _sig(gdi32.DeleteObject, wt.BOOL, wt.HANDLE)
    s.SetBkMode = _sig(gdi32.SetBkMode, ctypes.c_int, wt.HDC, ctypes.c_int)
    s.SetTextColor = _sig(gdi32.SetTextColor, wt.DWORD, wt.HDC, wt.DWORD)
    s.SelectObject = _sig(gdi32.SelectObject, wt.HANDLE, wt.HDC, wt.HANDLE)
    s.GetStockObject = _sig(gdi32.GetStockObject, wt.HANDLE, ctypes.c_int)
    s.DwmRegisterThumbnail = _sig(dwmapi.DwmRegisterThumbnail, ctypes.c_long, wt.HWND, wt.HWND,
                                  ctypes.POINTER(ctypes.c_void_p))
    s.DwmUpdateThumbnailProperties = _sig(dwmapi.DwmUpdateThumbnailProperties, ctypes.c_long,
                                          ctypes.c_void_p, ctypes.POINTER(DWM_THUMBNAIL_PROPERTIES))
    s.DwmUnregisterThumbnail = _sig(dwmapi.DwmUnregisterThumbnail, ctypes.c_long, ctypes.c_void_p)
    return s


# -- Pure helpers (tested on every platform) ---------------------------------------------------
def grid_columns(n: int, width: int, height: int, columns: int = 0) -> int:
    """Column count for `n` tiles (16:9 thumbnails, as large as possible) or the fixed `columns`."""
    if columns > 0:
        return columns
    n = max(1, n)
    best, best_w = 1, -1.0
    for c in range(1, n + 1):
        r = math.ceil(n / c)
        cw = (width - 2 * MARGIN - (c - 1) * GAP) / c
        ch = (height - 2 * MARGIN - (r - 1) * GAP) / r
        tw = min(cw, (ch - LABEL_H) * 16 / 9)
        if tw > best_w:
            best, best_w = c, tw
    return best


def tile_rects(n: int, width: int, height: int, columns: int = 0) -> list[tuple[int, int, int, int]]:
    """(x, y, w, h) of each tile in client coordinates, row by row."""
    if n <= 0:
        return []
    cols = grid_columns(n, width, height, columns)
    rows = math.ceil(n / cols)
    tw = (width - 2 * MARGIN - (cols - 1) * GAP) // cols
    th = (height - 2 * MARGIN - (rows - 1) * GAP) // rows
    return [(MARGIN + (i % cols) * (tw + GAP), MARGIN + (i // cols) * (th + GAP), tw, th) for i in range(n)]


def share_slice(items: list, share) -> list:
    """`share` = [i, n]: only the i-th of n equal parts (e.g. the left and right half)."""
    if not share:
        return items
    i, n = share[0] - 1, share[1]
    total = len(items)
    return items[math.floor(total * i / n):math.floor(total * (i + 1) / n)]


def hex_to_bgr(color) -> int | None:
    """'#rrggbb' -> the COLORREF value Windows expects (0x00bbggrr)."""
    if not isinstance(color, str) or len(color) != 7 or not color.startswith("#"):
        return None
    try:
        r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    except ValueError:
        return None
    return (b << 16) | (g << 8) | r


def fit_rect(src_w: int, src_h: int, box_w: int, box_h: int) -> tuple[int, int, int, int]:
    """(x, y, w, h) of a src_w x src_h picture fitted into the box, keeping its aspect ratio, centered."""
    if src_w <= 0 or src_h <= 0 or box_w <= 0 or box_h <= 0:
        return 0, 0, max(box_w, 0), max(box_h, 0)
    scale = min(box_w / src_w, box_h / src_h)
    w, h = max(1, round(src_w * scale)), max(1, round(src_h * scale))
    return (box_w - w) // 2, (box_h - h) // 2, w, h


def same_rect(a, b, tol: int = 3) -> bool:
    """Two [x, y, w, h] rectangles equal within a few pixels (windows are not always exact)."""
    return all(abs(p - q) < tol for p, q in zip(a, b))


def sort_clients(named: list, order) -> list:
    """Sort (name, item) pairs: first the names of `order` (lowercase, top first), then alphabetically."""
    rank = {str(n).lower(): i for i, n in enumerate(order or [])}
    return [it for _, it in sorted(named, key=lambda p: (rank.get(p[0].lower(), len(rank)), p[0].lower()))]


class PreviewOverlay:
    """Overlay protocol (`show(cfg, plan)`, `clear()`) for the Windows preview areas."""

    def __init__(self):
        self.available = True
        self._lock = threading.Lock()
        self._spec: dict | None = None      # what to show; written by show(), read by the thread
        self._areas: dict[int, dict] = {}   # hwnd -> {"tiles": [...], "label": str}; thread-owned
        self._thread: threading.Thread | None = None
        self._tid = 0
        self._ready = threading.Event()
        self._proc_ref = None               # keeps the WNDPROC callback alive
        self._sig: tuple = ()
        self._iconic: frozenset = frozenset()
        self._sizes: dict[int, tuple[int, int]] = {}   # client handle -> last restored size

    # -- Overlay protocol (called from the listener / web threads) ------------------------
    def show(self, cfg, plan) -> int:
        cells = []
        if plan is not None:
            for b in plan.blocked:
                if b.get("preview"):
                    cells.append({"rect": list(b["rect"]), "label": b.get("label") or "", "mode": b["preview"],
                                  "stack": None, "strip": False, "order": b.get("order") or [],
                                  "share": b.get("share"), "columns": b.get("columns") or 0})
            for sp in plan.stack_previews:      # strips on stacks: only the clients of that stack, or all
                cells.append({"rect": list(sp["rect"]), "label": "", "mode": sp["mode"],
                              "stack": list(sp["stack"]) if sp.get("stack") else None, "strip": True,
                              "order": sp.get("order") or [], "share": None, "columns": 0})
        if not cells:
            self.clear()
            return 0
        colors = {c: hex_to_bgr(v.get("color")) for c, v in cfg.characters.items() if v.get("color")}
        spec = {"cells": cells, "colors": colors, "caption": cfg.caption_re, "class": cfg.class_re}
        with self._lock:
            self._spec = spec
        self._post(MSG_REBUILD)
        return len(cells)

    def clear(self) -> None:
        with self._lock:
            self._spec = None
        if self._thread and self._thread.is_alive():
            self._post(MSG_CLEAR)

    # -- Thread management -------------------------------------------------------------------
    def _post(self, msg: int) -> None:
        self._ensure_thread()
        _dll().PostThreadMessageW(self._tid, msg, 0, 0)

    def _ensure_thread(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._ready.clear()
        self._thread = threading.Thread(target=self._run, name="fcwm-previews", daemon=True)
        self._thread.start()
        self._ready.wait(5)

    def _run(self) -> None:
        s, a = _dll(), w.api()
        self._tid = a.GetCurrentThreadId()
        msg = wt.MSG()
        s.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)     # creates this thread's message queue
        self._register_class()
        s.SetTimer(None, TIMER_ID, REFRESH_MS, None)
        self._ready.set()
        while s.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            try:
                if msg.message == MSG_REBUILD:
                    self._rebuild()
                elif msg.message == MSG_CLEAR:
                    self._destroy_all()
                elif msg.message == WM_TIMER and msg.wParam == TIMER_ID:
                    self._refresh_if_changed()
                else:
                    s.TranslateMessage(ctypes.byref(msg))
                    s.DispatchMessageW(ctypes.byref(msg))
            except Exception as e:  # noqa: BLE001 – one bad frame must not stop the thread
                log.warning("Vorschau: %s", e)
        self._destroy_all()

    def _register_class(self) -> None:
        s = _dll()
        self._proc_ref = WNDPROC(self._proc)
        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.lpfnWndProc = self._proc_ref
        wc.hInstance = s.GetModuleHandleW(None)
        wc.lpszClassName = "FcwmPreview"
        s.RegisterClassExW(ctypes.byref(wc))    # 0 if already registered (harmless)

    # -- Window procedure --------------------------------------------------------------------
    def _proc(self, hwnd, msg, wparam, lparam):
        s = _dll()
        if msg == WM_PAINT:
            self._paint(hwnd)
            return 0
        if msg == WM_LBUTTONDOWN:
            self._click(hwnd, lparam)
            return 0
        return s.DefWindowProcW(hwnd, msg, wparam, lparam)

    def _paint(self, hwnd) -> None:
        s, a = _dll(), w.api()
        ps = PAINTSTRUCT()
        hdc = s.BeginPaint(hwnd, ctypes.byref(ps))
        try:
            area = self._areas.get(hwnd, {"tiles": [], "label": ""})
            rc = wt.RECT()
            s.GetClientRect(hwnd, ctypes.byref(rc))
            _fill(s, hdc, rc, COLOR_BG)
            s.SetBkMode(hdc, TRANSPARENT)
            s.SelectObject(hdc, s.GetStockObject(DEFAULT_GUI_FONT))
            if not area["tiles"]:
                text_rect = wt.RECT(rc.left, rc.top, rc.right, rc.bottom)
                s.SetTextColor(hdc, COLOR_EMPTY)
                s.DrawTextW(hdc, area["label"] or "Preview", -1, ctypes.byref(text_rect),
                            DT_SINGLELINE | DT_VCENTER | DT_NOPREFIX)
            for t in area["tiles"]:
                x, y, tw, th = t["rect"]
                lab = wt.RECT(x, y + th - LABEL_H, x + tw, y + th)
                active = a.GetForegroundWindow() == t["src"]
                _fill(s, hdc, lab, COLOR_ACTIVE if active else COLOR_TILE)
                if t["color"] is not None:
                    _fill(s, hdc, wt.RECT(lab.left, lab.top, lab.left + 3, lab.bottom), t["color"])
                text = t["name"] + ("  (min)" if a.IsIconic(t["src"]) else "")
                text_rect = wt.RECT(lab.left + 7, lab.top, lab.right - 3, lab.bottom)
                s.SetTextColor(hdc, COLOR_TEXT_ACTIVE if active else COLOR_TEXT)
                s.DrawTextW(hdc, text, -1, ctypes.byref(text_rect),
                            DT_SINGLELINE | DT_VCENTER | DT_NOPREFIX | DT_END_ELLIPSIS)
        finally:
            s.EndPaint(hwnd, ctypes.byref(ps))

    def _click(self, hwnd, lparam) -> None:
        from .backend import Win32Backend
        x, y = lparam & 0xFFFF, (lparam >> 16) & 0xFFFF
        for t in self._areas.get(hwnd, {"tiles": []})["tiles"]:
            tx, ty, tw, th = t["rect"]
            if tx <= x < tx + tw and ty <= y < ty + th:
                Win32Backend._activate(t["src"])
                return

    # -- Building the areas (thread-owned) ---------------------------------------------------
    def _clients(self, spec) -> list:
        from .backend import Win32Backend, hwnd_of
        out = []
        for win in Win32Backend().list_windows():
            if not spec["caption"].search(win.caption):
                continue
            if spec["class"] is not None and not spec["class"].search(win.resource_class or ""):
                continue
            out.append((win, hwnd_of(win.id)))
        return out

    def _char(self, spec, win) -> str:
        m = spec["caption"].search(win.caption)
        if m and m.groupdict().get("char"):
            return m.group("char")
        return win.caption

    def _members(self, spec, cell, clients) -> list:
        if cell.get("mode") == "stack" and cell.get("stack"):
            # stack strip: the clients on that stack (same rectangle), without the topmost visible one
            # (clients come topmost first from the backend)
            inside = [(win, src) for win, src in clients if same_rect(win.geometry.as_list(), cell["stack"])]
            visible = [p for p in inside if not w.api().IsIconic(p[1])]
            top = visible[0] if visible else None
            members = [p for p in inside if p is not top]
            named = [(self._char(spec, win), (win, src)) for win, src in members]
            return sort_clients(named, cell["order"])
        named = [(self._char(spec, win), (win, src)) for win, src in clients]
        return share_slice(sort_clients(named, cell["order"]), cell["share"])

    def _rebuild(self) -> None:
        with self._lock:
            spec = self._spec
        self._destroy_all()
        if spec is None:
            return
        clients = self._clients(spec)
        self._sig = tuple(sorted(src for _, src in clients))
        self._iconic = self._minimized(clients)
        s, a = _dll(), w.api()
        hinst = s.GetModuleHandleW(None)
        for cell in spec["cells"]:
            x, y, cw, ch = cell["rect"]
            members = self._members(spec, cell, clients)
            if cell.get("strip") and not members:      # nothing to show: no strip (as on Linux)
                continue
            hwnd =s.CreateWindowExW(WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE, "FcwmPreview",
                                     "fcwm-preview", WS_POPUP | WS_VISIBLE, x, y, cw, ch,
                                     None, None, hinst, None)
            if not hwnd:
                log.warning("Vorschau: window could not be created")
                continue
            tiles = []
            for (win, src), (tx, ty, tw, th) in zip(members, tile_rects(len(members), cw, ch, cell["columns"])):
                thumb = ctypes.c_void_p()
                if s.DwmRegisterThumbnail(hwnd, src, ctypes.byref(thumb)) != 0:
                    continue
                props = DWM_THUMBNAIL_PROPERTIES()
                props.dwFlags = DWM_TNP_RECTDESTINATION | DWM_TNP_OPACITY | DWM_TNP_VISIBLE
                # keep the client's aspect ratio: fit into the tile above the name strip, centered
                box_w, box_h = tw - 4, th - LABEL_H - 2
                fx, fy, fw, fh = fit_rect(*self._size_of(src, win), box_w, box_h)
                left, top = tx + 2 + fx, ty + 2 + fy
                props.rcDestination = wt.RECT(left, top, left + fw, top + fh)
                props.opacity, props.fVisible = 255, True
                s.DwmUpdateThumbnailProperties(thumb, ctypes.byref(props))
                name = self._char(spec, win)
                tiles.append({"thumb": thumb, "src": src, "name": name,
                              "color": spec["colors"].get(name), "rect": (tx, ty, tw, th)})
            self._areas[hwnd] = {"tiles": tiles, "label": cell["label"]}
            a.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, w.SWP_NOMOVE | w.SWP_NOSIZE | w.SWP_NOACTIVATE)
            a.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
            s.InvalidateRect(hwnd, None, True)

    def _refresh_if_changed(self) -> None:
        with self._lock:
            spec = self._spec
        if spec is None or not self._areas:
            return
        clients = self._clients(spec)
        # clients appearing or disappearing: rebuild the tiles (destroying the windows flickers)
        if tuple(sorted(src for _, src in clients)) != self._sig:
            self._rebuild()
            return
        # minimized or restored: only repaint, the tile shows "(min)" and keeps its last size
        iconic = self._minimized(clients)
        if iconic != self._iconic:
            self._iconic = iconic
            for hwnd in list(self._areas):
                _dll().InvalidateRect(hwnd, None, True)

    @staticmethod
    def _minimized(clients) -> frozenset:
        a = w.api()
        return frozenset(src for _, src in clients if a.IsIconic(src))

    def _size_of(self, src, win) -> tuple[int, int]:
        """Size for the aspect ratio. A minimized window reports a tiny rectangle, so use the last
        size it had while it was restored (16:9 if it was never restored in this session)."""
        if not w.api().IsIconic(src):
            self._sizes[src] = (win.geometry.w, win.geometry.h)
        return self._sizes.get(src, (16, 9))

    def _destroy_all(self) -> None:
        s = _dll()
        for hwnd, area in list(self._areas.items()):
            for t in area["tiles"]:
                s.DwmUnregisterThumbnail(t["thumb"])
            s.DestroyWindow(hwnd)
        self._areas.clear()


def _fill(s, hdc, rect, bgr: int) -> None:
    brush = s.CreateSolidBrush(bgr)
    s.FillRect(hdc, ctypes.byref(rect), brush)
    s.DeleteObject(brush)
