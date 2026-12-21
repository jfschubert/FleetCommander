"""Windows 10/11: Win32 window backend and monitor detection (ctypes, no extra dependencies).

Beta: global hotkeys (hotkeys.py) and client previews (DWM thumbnails, see previews.py). Not there yet
(the Platform defaults apply, the web UI hides them): locking, separator lines, title bars and an autostart
service.
"""
from __future__ import annotations

from ...backends.base import Backend
from ...i18n import FcwmError
from ...monitors import Monitor
from ..base import Platform
from . import api


class WindowsPlatform(Platform):
    name = "windows"
    beta = True
    backend_names = ("auto", "win32")
    eve_class_regex = r"^exefile\.exe$"

    def __init__(self):
        api.enable_dpi_awareness()      # physical pixels for windows and monitors alike

    def get_backend(self, name: str = "auto") -> Backend:
        if name not in self.backend_names:
            raise FcwmError("no_backend", name=name)
        from .backend import Win32Backend
        return Win32Backend()

    def detect_monitors(self) -> list[Monitor]:
        from .monitors import detect_monitors
        return detect_monitors()

    def primary_output(self, max_age: float = 30.0) -> str | None:
        from .monitors import list_monitors
        return next((m.name for m in list_monitors() if m.primary), None)

    def overlays(self, backend):
        from .previews import PreviewOverlay
        return None, PreviewOverlay()
