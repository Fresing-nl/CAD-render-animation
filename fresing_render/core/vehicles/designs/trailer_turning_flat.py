"""Drawbar trailer whose front axle turns (task 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_turning_flat", "Flat bed, turning front axle", "trailer_drawbar", {
    "coupling": "drawbar", "front": "level", "frame": "ladder", "body": "open", "length": 7.1, "ahead": 1.94, "axles": 1, "axles_front": 1, "overhang": 1.4,
    "stand": "none", "lamps": "round", "frame_paint": "body"},
    weight=1, colour="RAL 3003", offered=False,
    about="An axle at each end, the front one turns with the drawbar.")
