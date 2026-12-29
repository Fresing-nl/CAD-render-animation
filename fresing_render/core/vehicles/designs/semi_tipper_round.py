"""Short, half-round and strong: gravel, sand, broken stone. The body tips to 45 degrees on a ram at the front (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_tipper_round", "Tipper, round steel body", "semi_tipper", {
    "frame": "tipper", "body": "tipper_round", "body_height": 1.495, "length": 7.9, "floor": 1.24, "ahead": 1.05, "width": 2.53, "axles": 3, "overhang": 0.88,
    "rim": "alu", "guards": "each", "legs_at": 1.66, "left": (("side_guard", {"bars": "3"}),), "right": (("side_guard", {"bars": "3"}),), "lamps": "strip"},
    weight=2, colour="RAL 2011",
    about="Short, half-round and strong: gravel, sand, broken stone. The body tips to 45 degrees on a ram at the front.")
