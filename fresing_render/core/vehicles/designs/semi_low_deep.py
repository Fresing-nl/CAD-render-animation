"""A bed of 7.55 x 2.74 m only 0.38 m above the road: big excavators, transformers, tall machines (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_low_deep", "Deep loader with a goose neck", "semi_low", {
    "frame": "well", "front": "goose", "body": "open", "frame_paint": "body", "bed": 7.55, "floor": 0.375, "ahead": 1.15, "neck": 2.6, "width": 2.74, "axles": 3,
    "spacing": 1.36, "tyre": "235/75R17.5x2", "guards": "none", "stand": "ram", "legs_at": 1.15, "steering": "led", "steered": 2, "permit": "yes", "edge": ("rings",),
    "lamps": "small"},
    weight=1, colour="RAL 3020",
    about="A bed of 7.55 x 2.74 m only 0.38 m above the road: big excavators, transformers, tall machines.")
