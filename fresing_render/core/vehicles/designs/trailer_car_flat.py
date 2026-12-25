"""Behind a car: a light flat bed (task 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_car_flat", "Flat bed, two axles", "trailer_car", {
    "coupling": "ball", "front": "level", "frame": "tray", "body": "open", "axle": "torsion", "length": 4.0, "ahead": 1.35, "floor": 0.68, "width": 1.8, "axles": 2,
    "tyre": "195/70R14", "stand": "jockey", "lamps": "small", "edge": ("rings",)},
    weight=1, colour="RAL 9006", offered=False,
    about="A light flat bed behind a car or a van.")
