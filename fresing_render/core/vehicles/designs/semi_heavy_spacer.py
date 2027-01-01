"""Two groups of four lines and a beam between them that pulls out: long, heavy loads. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_heavy_spacer", "Heavy modules with a long beam between them", "semi_heavy", {
    "edge": (), "frame": "between", "coupling": "module_bar", "front": "bar_front", "body": "open", "frame_kind": "spacer",
    "bed": 12.0, "axles_front": 4, "axles": 4, "permit": "yes", "axle": "swing", "tyre": "215/75R17.5x2",
    "stand": "none", "steering": "lines", "spacing": 1.5, "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 6005", offered=False,
    about="Two groups of four lines and a beam between them that pulls out: long, heavy loads.")
