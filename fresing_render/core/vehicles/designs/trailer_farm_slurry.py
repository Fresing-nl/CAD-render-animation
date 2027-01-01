"""Slurry tank (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_farm_slurry", "Slurry tank", "trailer_farm", {
    "coupling": "bar", "front": "level", "frame": "farm", "body": "slurry", "length": 6.4, "ahead": 1.6, "axle": "leaf", "axles": 2,
    "floor": 1.38, "width": 2.55, "body_height": 1.9, "tyre": "710/50R26.5", "spacing": 1.65},
    weight=1, colour="RAL 6005", offered=False,
    about="A tank for 18 m³ on wide tyres, an arm that sucks it full.")
