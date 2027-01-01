"""Behind a tipper truck: it tips to the rear, to the left and to the right. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_tipper_three", "Tipper to three sides", "trailer_drawbar", {
    "frame": "tipper_short", "body": "tipper_three", "coupling": "bar", "stand": "support", "front": "level", "length": 5.75, "axles": 2, "lamps": "round"},
    weight=1, colour="RAL 3020", offered=False,
    about="Behind a tipper truck: it tips to the rear, to the left and to the right.")
