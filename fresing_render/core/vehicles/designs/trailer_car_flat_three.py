"""Flat bed, three axles (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_car_flat_three", "Flat bed, three axles", "trailer_car", {
    "coupling": "ball", "front": "level", "frame": "tray", "body": "open", "axle": "torsion", "length": 6.0, "ahead": 1.6, "floor": 0.66,
    "width": 2.2, "axles": 3, "tyre": "195/55R10", "stand": "jockey", "lamps": "small", "edge": ("rings",)},
    weight=1, colour="RAL 9006", offered=False,
    about="A flat bed 6 m long over its small wheels.")
