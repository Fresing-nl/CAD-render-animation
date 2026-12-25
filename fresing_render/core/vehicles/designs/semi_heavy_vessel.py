"""Two beams between ten lines, open in the middle: a tank of 4.0 m across lies low between them. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_heavy_vessel", "Heavy modules with a tank between them", "semi_heavy", {
    "edge": (), "frame": "between", "coupling": "king_pin", "front": "heavy", "body": "open", "frame_kind": "vessel",
    "bed": 11.0, "floor": 0.55, "axles_front": 4, "axles": 6, "permit": "yes", "widen": 1.5,
    "load": "heavy_tank", "load_length": 8.2, "load_across": 4.0, "axle": "swing", "tyre": "215/75R17.5x2", "stand": "prop",
    "steering": "lines", "spacing": 1.5, "neck": 3.9, "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 5005", offered=False,
    about="Two beams between ten lines, open in the middle: a tank of 4.0 m across lies low between them.")
