"""A wind turbine transport put in the scene (task 0884n): every vehicle of ``core/vehicles/wind_convoy.py`` on its place, ordinary vehicles from then on."""
from __future__ import annotations

import math

from ..core.vehicles import wind_convoy as W
from . import lamps, vehicles


def add(scene, row, at=(0.0, 0.0, 0.0), heading: float = 0.0, parts: bool = False) -> list:
    """``row`` = ``W.transport(...)`` or ``W.day(...)``; ``at`` = where the first one's nose stands. Returns the objects, front to rear."""
    c, s = math.cos(heading), math.sin(heading)
    out = [vehicles.add(scene, q.spec, (at[0] + q.x * c - q.y * s, at[1] + q.x * s + q.y * c, at[2]), heading, q.name, parts=parts, lights=False) for q in row]
    lamps.refresh(scene)
    return out


def transport(scene, job: str, at=(0.0, 0.0, 0.0), heading: float = 0.0, parts: bool = False, **choices) -> list:
    return add(scene, W.transport(job, **choices), at, heading, parts)
