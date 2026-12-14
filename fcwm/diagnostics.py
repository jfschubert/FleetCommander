"""Debug info for the web UI settings (and error reports)."""
from __future__ import annotations

import functools
import importlib.util
import os
import platform
import sys

from . import __version__
from . import platforms


def _has_module(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except ModuleNotFoundError:   # parent package missing (e.g. "ruamel" for "ruamel.yaml")
        return False


@functools.cache
def static_info() -> dict:
    """Does not change at runtime – determine only once."""
    return {
        "fcwm": __version__,
        "python": platform.python_version(),
        "kernel": platform.release(),
        **platforms.current().diagnostics(),     # session, desktop, window manager versions …
        "pyqt_webengine": _has_module("PyQt6.QtWebEngineWidgets"),
        "ruamel": _has_module("ruamel.yaml"),
        "executable": sys.executable,
    }


def info(app, placer, host: str, port: int) -> dict:
    status = placer.status()
    return {
        **static_info(),
        "backend": app.backend.name,
        "listener": status.get("listener", ""),
        "listener_running": bool(status.get("running")),
        "features": list(status.get("features") or []),
        "active_profile": status.get("effective_profile") or "",
        "config": str(app.cfg.path),
        "state_file": str(placer.state_path),
        "web": f"http://{host}:{port}/",
        "pid": os.getpid(),
    }
