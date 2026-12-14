"""Platform integration – see base.Platform. `current()` returns the one for this system."""
from __future__ import annotations

import functools
import sys

from ..i18n import FcwmError
from .base import Overlay, Platform

__all__ = ["Overlay", "Platform", "current"]


@functools.cache
def current() -> Platform:
    if sys.platform.startswith("linux"):
        from .linux import LinuxPlatform
        return LinuxPlatform()
    if sys.platform == "win32":
        from .windows import WindowsPlatform
        return WindowsPlatform()
    raise FcwmError("unsupported_platform", name=sys.platform)
