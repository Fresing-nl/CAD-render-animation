"""Short and lower, two axles: a door with steps in the side, a tail lift, a flat cooling machine with two fans (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_reefer_town", "Refrigerated, for shops", "semi_reefer", {
    "frame": "ladder", "body": "reefer", "body_cooler": "slim", "body_side": "door", "body_height": 2.45, "length": 11.1, "floor": 1.25, "ahead": 1.35,
    "coupling_z": 1.12, "width": 2.58, "axles": 2, "overhang": 1.89, "guards": "each", "legs_at": 2.4, "left": ("skirt",), "right": ("skirt",),
    "under": (("air_tanks", {"number": "1"}),), "rear": ("tail_lift",), "lamps": "round"},
    weight=1.5, colour="RAL 6018",
    about="Short and lower, two axles: a door with steps in the side, a tail lift, a flat cooling machine with two fans.")
