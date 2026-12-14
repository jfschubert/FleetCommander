"""Window backends: list, move, stack and activate windows. The platform picks one (fcwm.platforms)."""
from __future__ import annotations

from .base import Backend, Placement, Window

__all__ = ["Backend", "Placement", "Window"]
