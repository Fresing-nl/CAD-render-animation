"""Long, high and light, with a rolled cover, rear doors and a small grain slide: grain, wood chips, scrap (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_tipper_box", "Tipper, long aluminium box", "semi_tipper", {
    "frame": "tipper", "body": "tipper_box", "body_height": 2.05, "length": 11.5, "floor": 1.27, "ahead": 1.05, "axles": 3, "overhang": 1.48, "guards": "wide",
    "legs_at": 2.35, "left": ("tool_box", "side_guard"), "right": ("side_guard",), "under": ("air_tanks",), "lamps": "round"},
    weight=1.5, colour="RAL 9006",
    about="Long, high and light, with a rolled cover, rear doors and a small grain slide: grain, wood chips, scrap.")
