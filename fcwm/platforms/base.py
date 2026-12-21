"""What the core (layout, auto-placement, web UI, CLI) needs from the operating system.

One subclass per system lives in this package (`linux/`). Everything that talks to the
desktop – moving windows, finding monitors, overlays, title bars, the background service –
goes through it; the rest of fcwm stays the same on every platform. Optional features
default to "not available", so a new platform can start with windows and monitors only.
"""
from __future__ import annotations

import webbrowser
from abc import ABC, abstractmethod
from typing import Protocol

from ..backends.base import Backend
from ..config import Config
from ..monitors import Monitor


class Overlay(Protocol):
    """Windows drawn over the clients for the active layout (separator lines, previews)."""

    def show(self, cfg: Config, plan) -> int:
        """Show the overlay for `plan` (None: remove it). Returns the number of drawn items."""

    def clear(self) -> None: ...


class Platform(ABC):
    name = "base"
    beta = False                                 # shown as "Beta" in the web UI
    backend_names: tuple[str, ...] = ("auto",)   # choices for settings.backend / --backend
    log_hint = ""                                # where to look when the service does not start
    eve_class_regex = ""                         # window class of EVE clients for `fcwm init`

    # -- Windows and monitors (required) ------------------------------------------------
    @abstractmethod
    def get_backend(self, name: str = "auto") -> Backend: ...

    @abstractmethod
    def detect_monitors(self) -> list[Monitor]:
        """Monitors sorted left to right (then top to bottom); raises FcwmError if none are found."""

    def primary_output(self, max_age: float = 30.0) -> str | None:
        """Name of the primary monitor, if the system knows one."""
        return None

    # -- Overlays -------------------------------------------------------------------------
    def overlays(self, backend: Backend) -> tuple[Overlay | None, Overlay | None]:
        """(separator lines, client previews) for this backend, or None where unsupported."""
        return None, None

    # -- Title bars of the EVE clients ---------------------------------------------------
    def titlebar_available(self) -> bool:
        return False

    def titlebar_apply(self, cfg: Config) -> int:
        """Apply the title bar settings (hide/colors) to the clients. Returns the number of rules."""
        return 0

    def titlebar_sync(self, cfg: Config) -> None:
        """Like titlebar_apply, but only if something changed (cheap, called after config reloads)."""

    # -- Background service ----------------------------------------------------------------
    def service_installed(self) -> bool:
        return False

    def service_active(self) -> bool:
        return False

    def service_start(self) -> bool:
        """Start the installed service. Returns False if that failed."""
        return False

    def service_restart(self) -> None:
        raise RuntimeError("no fcwm service on this system")

    # -- Desktop ---------------------------------------------------------------------------
    def open_url(self, url: str) -> None:
        webbrowser.open(url)

    def cleanup(self) -> dict[str, int]:
        """Remove everything fcwm left behind in the session (the configuration stays)."""
        return {}

    def diagnostics(self) -> dict:
        """System details for the debug info (versions of the desktop components etc.)."""
        return {}
