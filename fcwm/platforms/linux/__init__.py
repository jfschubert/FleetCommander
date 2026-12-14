"""Linux: KDE Plasma via KWin (Wayland and X11), with wmctrl/xdotool as the plain X11 fallback.

The KWin pieces (window backend, separators, previews) are KWin scripts loaded over D-Bus,
title bars are KWin window rules, and the background service is a systemd user unit.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess

from ...backends.base import Backend
from ...config import Config
from ...i18n import FcwmError
from ...monitors import Monitor
from ..base import Overlay, Platform
from . import monitors, titlebar

SERVICE = "fcwm.service"
# all KWin scripts the tool keeps loaded
PLUGINS = ("fcwm_listener", "fcwm_separators", "fcwm_previews",
           "evewm_listener", "evewm_separators", "evewm_previews")   # incl. former name


def _busctl(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["busctl", "--user", "call", *args], capture_output=True, text=True)


def _systemctl(*args: str, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(["systemctl", "--user", *args], **kw)


def _version_of(*cmd: str) -> str:
    """First version number from `<program> --version`, otherwise ""."""
    if not shutil.which(cmd[0]):
        return ""
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""
    m = re.search(r"\d+(?:\.\d+)+", out)
    return m.group(0) if m else ""


class LinuxPlatform(Platform):
    name = "linux"
    backend_names = ("auto", "kwin", "x11")
    log_hint = "journalctl --user -u fcwm"
    eve_class_regex = "^steam_app_8500$"         # Steam/Proton

    # -- Windows and monitors -------------------------------------------------------------
    def get_backend(self, name: str = "auto") -> Backend:
        """auto: KWin if reachable (Wayland and X11), otherwise wmctrl/xdotool on X11."""
        from .kwin import KWinBackend, kwin_available
        if name == "kwin" or (name == "auto" and kwin_available()):
            return KWinBackend()
        if name == "x11" or (name == "auto" and os.environ.get("DISPLAY")):
            if name == "auto" and os.environ.get("WAYLAND_DISPLAY"):
                raise FcwmError("wayland_no_kwin")
            from .x11 import X11Backend
            return X11Backend()
        raise FcwmError("no_backend", name=name)

    def detect_monitors(self) -> list[Monitor]:
        return monitors.detect_monitors()

    def primary_output(self, max_age: float = 30.0) -> str | None:
        return monitors.primary_output(max_age)

    # -- Overlays (KWin scripts; they need the KWin listener) ------------------------------
    def overlays(self, backend: Backend) -> tuple[Overlay | None, Overlay | None]:
        if "lock" not in backend.listener_features:
            return None, None
        from .previews import PreviewOverlay
        from .separators import SeparatorOverlay
        return SeparatorOverlay(), PreviewOverlay()

    # -- Title bars (KWin window rules) ------------------------------------------------------
    def titlebar_available(self) -> bool:
        return titlebar.available()

    def titlebar_apply(self, cfg: Config) -> int:
        return titlebar.apply_rules(cfg)

    def titlebar_sync(self, cfg: Config) -> None:
        titlebar.sync(cfg)

    # -- systemd user service -----------------------------------------------------------------
    def service_installed(self) -> bool:
        return _systemctl("cat", SERVICE, capture_output=True).returncode == 0

    def service_active(self) -> bool:
        return _systemctl("is-active", SERVICE, capture_output=True, text=True).stdout.strip() == "active"

    def service_start(self) -> bool:
        return _systemctl("start", SERVICE).returncode == 0

    def service_restart(self) -> None:
        if _systemctl("restart", SERVICE).returncode != 0:
            raise RuntimeError("systemctl --user restart fcwm failed")

    # -- Desktop ---------------------------------------------------------------------------------
    def open_url(self, url: str) -> None:
        if shutil.which("xdg-open"):
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)

    def cleanup(self) -> dict[str, int]:
        """Loaded KWin scripts, global shortcuts, our own window rules and color schemes."""
        unloaded = 0
        for plugin in PLUGINS:
            r = _busctl("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "unloadScript", "s", plugin)
            unloaded += r.stdout.strip().endswith("true")
        names = _busctl("org.kde.KWin", "/component/kwin", "org.kde.kglobalaccel.Component", "shortcutNames").stdout
        shortcuts = 0
        for name in {n for n in names.split('"') if n.startswith(("fcwm-", "evewm-"))}:
            r = _busctl("org.kde.kglobalaccel", "/kglobalaccel", "org.kde.KGlobalAccel", "unregister", "ss", "kwin", name)
            shortcuts += r.stdout.strip().endswith("true")
        rules = titlebar.remove_rules()
        if rules:
            _busctl("org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure")
        return {"scripts": unloaded, "shortcuts": shortcuts, "rules": rules}

    def diagnostics(self) -> dict:
        session = os.environ.get("XDG_SESSION_TYPE", "")
        return {
            "session": session or ("wayland" if os.environ.get("WAYLAND_DISPLAY")
                                   else "x11" if os.environ.get("DISPLAY") else ""),
            "desktop": os.environ.get("XDG_CURRENT_DESKTOP", ""),
            "kwin": _version_of("kwin_wayland", "--version") or _version_of("kwin_x11", "--version"),
            "plasma": _version_of("plasmashell", "--version"),
        }
