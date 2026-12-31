"""Smooth sandwich walls with rounded aluminium corners, a pallet box under the floor (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_box_long", "Box, smooth, three axles", "semi_box", {
    "frame": "ladder", "body": "box", "length": 13.6, "floor": 1.27, "ahead": 1.6, "axles": 3, "overhang": 3.06, "guards": "wide", "legs_at": 2.55,
    "left": ("side_guard",), "right": ("side_guard",), "under": ("pallet_box", "air_tanks"), "lamps": "strip"},
    weight=3, version=2, colour="RAL 3020",
    about="Smooth sandwich walls with rounded aluminium corners, a pallet box under the floor.")
