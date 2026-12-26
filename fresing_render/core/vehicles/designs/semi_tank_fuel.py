"""Low, with a flat-sided section, five lids and a walkway on top, valves and hose tubes at the sides (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_tank_fuel", "Tank for fuel", "semi_tank", {
    "frame": "tank", "body": "tank_fuel", "length": 11.25, "floor": 1.22, "ahead": 1.25, "width": 2.53, "axles": 3, "overhang": 1.28, "rim": "alu", "guards": "wide", "legs_at": 2.05,
    "left": ("valves", "side_guard"), "right": ("hose_tubes", "side_guard"), "lamps": "strip"},
    weight=2, colour="RAL 9016",
    about="Low, with a flat-sided section, five lids and a walkway on top, valves and hose tubes at the sides.")
