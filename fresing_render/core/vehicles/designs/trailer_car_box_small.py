"""Open box, one axle (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_car_box_small", "Open box, one axle", "trailer_car", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "small_box", "axle": "beside",
    "tyre": "155/80R13", "axles": 1, "length": 2.04, "ahead": 1.15, "floor": 0.56, "width": 1.16, "body_height": 0.35},
    weight=3, colour="RAL 9006", offered=False,
    about="The small box with boards most people know: 2.0 m long.")
