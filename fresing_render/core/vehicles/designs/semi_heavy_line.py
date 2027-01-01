"""One row of ten lines, every one steers; up to twenty lines. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_heavy_line", "Heavy modules on a neck", "semi_heavy", {
    "edge": (), "frame": "module_rows", "coupling": "king_pin", "front": "heavy", "body": "open", "frame_side": "one",
    "width": 3.0, "axles": 10, "permit": "yes", "axle": "swing", "tyre": "215/75R17.5x2", "stand": "prop",
    "steering": "lines", "spacing": 1.5, "neck": 3.9, "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 2002", offered=False,
    about="One row of ten lines, every one steers; up to twenty lines.")
