"""Curtains, two axles, the front one turns (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_turning_curtain", "Curtains, two axles, the front one turns", "trailer_drawbar", {
    "coupling": "drawbar", "front": "level", "frame": "ladder", "body": "curtain", "length": 7.1, "ahead": 1.94, "axles": 1, "axles_front": 1,
    "overhang": 1.4, "stand": "none", "lamps": "strip"},
    weight=1, colour="RAL 6029", offered=False,
    about="A curtain body on an axle at each end.")
