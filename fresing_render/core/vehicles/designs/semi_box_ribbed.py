"""Older and shorter: walls of pressed steel, twin wheels, legs on small rollers (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_box_ribbed", "Box, ribbed steel, two axles", "semi_box", {
    "frame": "ladder", "body": "box", "body_walls": "ribbed", "body_height": 2.5, "length": 11.2, "floor": 1.3, "ahead": 1.3, "width": 2.5, "axles": 2, "overhang": 1.99,
    "tyre": "295/80R22.5x2", "guards": "each", "stand": "wheel", "legs_at": 2.35, "left": (("side_guard", {"bars": "3"}),), "right": (("side_guard", {"bars": "3"}),),
    "under": (("air_tanks", {"number": "1"}),), "lamps": "old"},
    weight=1, colour="RAL 1015",
    about="Older and shorter: walls of pressed steel, twin wheels, legs on small rollers.")
