"""Today's motorway trailer: skirts along the sides, forged wheels, strip lamps (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_curtain_long", "Curtain side, smooth", "semi_curtain", {
    "frame": "ladder", "body": "curtain", "length": 13.6, "floor": 1.27, "ahead": 1.6, "axles": 3, "overhang": 3.06, "rim": "alu", "guards": "wide", "legs_at": 2.55,
    "left": ("skirt",), "right": ("skirt",), "under": ("air_tanks",), "lamps": "strip"},
    weight=3, version=2, colour="RAL 5017",
    about="Today's motorway trailer: skirts along the sides, forged wheels, strip lamps.")
