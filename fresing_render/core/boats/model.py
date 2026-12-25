"""What a design's ``make`` gives (task 0837c1)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Move:
    """A part that moves: about the line through ``at`` along ``axis`` (``how`` = "turn", degrees) or along it ("slide", metres), from ``lo``
    to ``hi``; ``on`` = the part it rides on ("body" = the boat). ``free``: it goes round without end (propeller, radar)."""
    at: tuple
    axis: tuple = (0, 0, 1)
    how: str = "turn"
    lo: float = -180.0
    hi: float = 180.0
    on: str = "body"
    free: bool = False
    title: str = ""


@dataclass
class Model:
    """One boat's shape at one level."""
    parts: list                                             # vehicles.kit.Part: mat = a key of looks.py, node = a key of ``moves`` or "body"
    hull: tuple = ()                                        # (points, triangles) of the closed hull with keel, without propellers: what floats
    lamps: list = field(default_factory=list)               # core.lamps.Lamp
    moves: dict = field(default_factory=dict)               # node -> Move
    logo: list = field(default_factory=list)                # places for the company's logo: (point, normal, width, height)
    deck: tuple = ()                                        # the free deck for cargo: (x0, x1, y0, y1, z)
    many: list = field(default_factory=list)                # shapes that are repeated: (unit's id, its choices, [(x, y, z, turn about z in radians), …]) – ship_frame.Unit
