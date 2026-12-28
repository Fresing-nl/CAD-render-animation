"""Thick smooth walls 2.60 m wide, a tall cooling machine, stainless rear, pallet box and fuel tank (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_reefer_long", "Refrigerated, long distance", "semi_reefer", {
    "frame": "ladder", "body": "reefer", "length": 13.6, "floor": 1.28, "ahead": 1.6, "width": 2.6, "axles": 3, "overhang": 3.08, "rim": "alu", "guards": "wide",
    "legs_at": 2.5, "left": ("fuel_tank", "side_guard"), "right": ("side_guard",), "under": ("pallet_box", "air_tanks"), "lamps": "strip"},
    weight=3, version=2, colour="RAL 9016",
    about="Thick smooth walls 2.60 m wide, a tall cooling machine, stainless rear, pallet box and fuel tank.")
