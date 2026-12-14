"""Monitors as the layout sees them; detecting them is up to the platform (fcwm.platforms)."""
from __future__ import annotations

from dataclasses import dataclass

from .geometry import Rect


@dataclass
class Monitor:
    name: str
    geometry: Rect              # logical coordinates (after rotation and scaling)
    scale: float = 1.0
    primary: bool = False
    workarea: Rect | None = None  # work area without panels (if the backend knows it)
    manufacturer: str = ""        # from the monitor's EDID data (only available via KWin)
    model: str = ""
    serial: str = ""

    def to_dict(self) -> dict:
        return {"name": self.name, "geometry": self.geometry.as_list(), "scale": self.scale,
                "primary": self.primary,
                "workarea": self.workarea.as_list() if self.workarea else None,
                "manufacturer": self.manufacturer, "model": self.model, "serial": self.serial}


def mark_primary(monitors: list[Monitor]) -> list[Monitor]:
    """Marks the system's primary monitor if the source of `monitors` did not."""
    if not any(m.primary for m in monitors):
        from .platforms import current      # late: the platform modules import Monitor from here
        p = current().primary_output()
        for m in monitors:
            m.primary = m.name == p
    return monitors
