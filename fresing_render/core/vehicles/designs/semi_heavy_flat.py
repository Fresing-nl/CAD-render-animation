"""A level steel deck of 12 x 3 m at 1.18 m on eight steered lines: transformers, vessels, whole machines (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_heavy_flat", "Heavy modules, eight axle lines", "semi_heavy", {
    "frame": "modules", "front": "heavy", "axle": "swing", "body": "open", "frame_paint": "body", "floor": 1.175, "ahead": 1.1, "neck": 3.35, "width": 3.0, "axles": 8,
    "spacing": 1.5, "tyre": "215/75R17.5x2", "guards": "none", "stand": "prop", "legs_at": 3.0, "steering": "lines", "permit": "yes", "lamps": "small"},
    weight=2, colour="RAL 1003",
    about="A level steel deck of 12 x 3 m at 1.18 m on eight steered lines: transformers, vessels, whole machines.")
