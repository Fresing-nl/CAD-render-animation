"""Older and plainer: aluminium boards under the curtain, open guard rails, round lamps, a spare wheel (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_curtain_boards", "Curtain side with drop boards", "semi_curtain", {
    "frame": "ladder", "body": "curtain", "body_boards": "yes", "body_height": 2.69, "length": 13.6, "floor": 1.27, "ahead": 1.6, "axles": 3, "overhang": 3.08,
    "guards": "each", "legs_at": 2.5, "left": ("tool_box", "side_guard"), "right": ("side_guard",), "under": ("spare_wheel", "air_tanks"), "lamps": "round"},
    weight=1.5, colour="RAL 6005",
    about="Older and plainer: aluminium boards under the curtain, open guard rails, round lamps, a spare wheel.")
