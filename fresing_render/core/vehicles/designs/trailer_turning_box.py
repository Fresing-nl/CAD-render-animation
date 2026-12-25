"""Box, three axles, the front one turns (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_turning_box", "Box, three axles, the front one turns", "trailer_drawbar", {
    "coupling": "drawbar", "front": "level", "frame": "ladder", "body": "box", "length": 8.2, "ahead": 1.94, "axles": 2, "axles_front": 1,
    "overhang": 1.6, "stand": "none", "lamps": "strip"},
    weight=1, colour="RAL 3020", offered=False,
    about="One axle that turns in front, two behind.")
